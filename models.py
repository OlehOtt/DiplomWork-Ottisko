"""Data models for knowledge bases, documents, and chunks."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class KnowledgeBase:
    id: str
    name: str
    description: str
    created_at: datetime
    document_count: int = 0


@dataclass
class Document:
    id: str
    kb_id: str
    filename: str
    file_path: str
    upload_date: datetime


@dataclass
class Chunk:
    id: str
    doc_id: str
    chunk_index: int
    text: str
    distance: float | None = None
