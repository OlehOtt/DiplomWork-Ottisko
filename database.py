"""SQLite database layer with sqlite-vec vector search."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from typing import Any, Generator

import sqlite_vec
from sqlite_vec import serialize_float32

from utils import DB_PATH, ensure_data_dirs, generate_id

logger = logging.getLogger(__name__)

_connection: sqlite3.Connection | None = None


def get_connection() -> sqlite3.Connection:
    """Return the shared SQLite connection, creating it if needed."""
    global _connection
    if _connection is None:
        ensure_data_dirs()
        _connection = sqlite3.connect(DB_PATH, check_same_thread=False)
        _connection.row_factory = sqlite3.Row
        _connection.execute("PRAGMA foreign_keys = ON")
        _init_connection(_connection)
        _init_schema(_connection)
        logger.info("Database initialized at %s", DB_PATH)
    return _connection


def _init_connection(conn: sqlite3.Connection) -> None:
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    version = conn.execute("SELECT vec_version()").fetchone()[0]
    logger.info("sqlite-vec loaded, vec_version=%s", version)


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS knowledge_bases (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            kb_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (kb_id) REFERENCES knowledge_bases(id) ON DELETE CASCADE
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING vec0(
            doc_id TEXT,
            kb_id TEXT,
            chunk_index INTEGER,
            embedding float[384],
            +text TEXT
        );
        """
    )
    conn.commit()


@contextmanager
def transaction() -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def close_connection() -> None:
    """Close the shared database connection."""
    global _connection
    if _connection is not None:
        _connection.close()
        _connection = None
        logger.info("Database connection closed")


def get_all_kbs() -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT
            kb.id,
            kb.name,
            kb.description,
            kb.created_at,
            COUNT(d.id) AS document_count
        FROM knowledge_bases kb
        LEFT JOIN documents d ON d.kb_id = kb.id
        GROUP BY kb.id
        ORDER BY kb.created_at DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def get_kb(kb_id: str) -> dict[str, Any] | None:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT
            kb.id,
            kb.name,
            kb.description,
            kb.created_at,
            COUNT(d.id) AS document_count
        FROM knowledge_bases kb
        LEFT JOIN documents d ON d.kb_id = kb.id
        WHERE kb.id = ?
        GROUP BY kb.id
        """,
        (kb_id,),
    ).fetchone()
    return dict(row) if row else None


def insert_kb(name: str, description: str = "") -> str:
    kb_id = generate_id()
    conn = get_connection()
    conn.execute(
        "INSERT INTO knowledge_bases (id, name, description) VALUES (?, ?, ?)",
        (kb_id, name.strip(), description.strip()),
    )
    conn.commit()
    logger.info("Created knowledge base %s (%s)", name, kb_id)
    return kb_id


def delete_kb(kb_id: str) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM chunks WHERE kb_id = ?", (kb_id,))
    conn.execute("DELETE FROM knowledge_bases WHERE id = ?", (kb_id,))
    conn.commit()
    logger.info("Deleted knowledge base %s", kb_id)


def get_documents(kb_id: str) -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT id, kb_id, filename, file_path, upload_date
        FROM documents
        WHERE kb_id = ?
        ORDER BY upload_date DESC
        """,
        (kb_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def insert_document(kb_id: str, filename: str, file_path: str) -> str:
    doc_id = generate_id()
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO documents (id, kb_id, filename, file_path)
        VALUES (?, ?, ?, ?)
        """,
        (doc_id, kb_id, filename, file_path),
    )
    conn.commit()
    logger.info("Inserted document %s into KB %s", filename, kb_id)
    return doc_id


def get_document(doc_id: str) -> dict[str, Any] | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT id, kb_id, filename, file_path, upload_date FROM documents WHERE id = ?",
        (doc_id,),
    ).fetchone()
    return dict(row) if row else None


def delete_document(doc_id: str) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
    conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.commit()
    logger.info("Deleted document %s", doc_id)


def insert_chunk(
    doc_id: str,
    kb_id: str,
    chunk_index: int,
    text: str,
    embedding: list[float],
) -> None:
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO chunks (doc_id, kb_id, chunk_index, embedding, text)
        VALUES (?, ?, ?, ?, ?)
        """,
        (doc_id, kb_id, chunk_index, serialize_float32(embedding), text),
    )


def insert_chunks_batch(
    doc_id: str,
    kb_id: str,
    chunks: list[tuple[int, str, list[float]]],
) -> None:
    conn = get_connection()
    with conn:
        for chunk_index, text, embedding in chunks:
            conn.execute(
                """
                INSERT INTO chunks (doc_id, kb_id, chunk_index, embedding, text)
                VALUES (?, ?, ?, ?, ?)
                """,
                (doc_id, kb_id, chunk_index, serialize_float32(embedding), text),
            )
    logger.info("Inserted %d chunks for document %s", len(chunks), doc_id)


def search_chunks(
    query_embedding: list[float],
    kb_id: str,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Find the closest chunks in a knowledge base using cosine distance."""
    conn = get_connection()
    query_blob = serialize_float32(query_embedding)

    rows = conn.execute(
        """
        SELECT
            doc_id,
            chunk_index,
            text,
            distance
        FROM chunks
        WHERE embedding MATCH ?
          AND kb_id = ?
        ORDER BY distance
        LIMIT ?
        """,
        (query_blob, kb_id, top_k),
    ).fetchall()

    return [dict(row) for row in rows]
