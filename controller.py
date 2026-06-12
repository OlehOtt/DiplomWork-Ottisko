"""Business logic orchestrating database, embeddings, PDF processing, and Ollama."""

from __future__ import annotations

import logging
from pathlib import Path

import database as db
import embedding
import ollama_client
import pdf_processor
from utils import copy_upload, kb_upload_dir, safe_delete_path

logger = logging.getLogger(__name__)

PROMPT_TEMPLATE = """You are an assistant that answers questions based only on the provided context.
If the context does not contain enough information, say that you cannot answer from the provided documents.

Context:
{context}

Question: {question}
Answer:"""


class Controller:
    """Central controller for knowledge base operations."""

    def get_all_knowledge_bases(self) -> list[dict]:
        return db.get_all_kbs()

    def get_knowledge_base(self, kb_id: str) -> dict | None:
        return db.get_kb(kb_id)

    def create_knowledge_base(self, name: str, description: str = "") -> str:
        if not name.strip():
            raise ValueError("Knowledge base name is required.")
        kb_id = db.insert_kb(name, description)
        kb_upload_dir(kb_id)
        return kb_id

    def delete_knowledge_base(self, kb_id: str) -> None:
        documents = db.get_documents(kb_id)
        for document in documents:
            safe_delete_path(document["file_path"])
        upload_dir = kb_upload_dir(kb_id)
        if upload_dir.exists():
            for file_path in upload_dir.iterdir():
                if file_path.is_file():
                    file_path.unlink()
        db.delete_kb(kb_id)

    def get_documents(self, kb_id: str) -> list[dict]:
        return db.get_documents(kb_id)

    def delete_document(self, doc_id: str) -> None:
        document = db.get_document(doc_id)
        if document:
            safe_delete_path(document["file_path"])
        db.delete_document(doc_id)

    def upload_pdf(self, kb_id: str, file_path: str, progress_callback=None) -> str:
        """Process a PDF: copy, extract, chunk, embed, and store."""
        source = Path(file_path)
        if source.suffix.lower() != ".pdf":
            raise ValueError("Only PDF files are supported.")

        dest = copy_upload(kb_id, source)
        doc_id = db.insert_document(kb_id, dest.name, str(dest))

        if progress_callback:
            progress_callback(10, "Extracting text...")

        text = pdf_processor.extract_text(str(dest))
        if not text.strip():
            db.delete_document(doc_id)
            safe_delete_path(dest)
            raise ValueError(f"No text could be extracted from {source.name}.")

        if progress_callback:
            progress_callback(25, "Chunking text...")

        chunks = pdf_processor.chunk_text(text)
        if not chunks:
            db.delete_document(doc_id)
            safe_delete_path(dest)
            raise ValueError(f"No chunks created from {source.name}.")

        if progress_callback:
            progress_callback(40, f"Embedding {len(chunks)} chunks...")

        embeddings = embedding.encode_batch(chunks)
        chunk_records = [
            (index, chunk_text, vector)
            for index, (chunk_text, vector) in enumerate(zip(chunks, embeddings))
        ]

        if progress_callback:
            progress_callback(80, "Saving to database...")

        db.insert_chunks_batch(doc_id, kb_id, chunk_records)

        if progress_callback:
            progress_callback(100, "Done")

        logger.info("Uploaded PDF %s to KB %s (%d chunks)", dest.name, kb_id, len(chunks))
        return doc_id

    def search_relevant_chunks(self, question: str, kb_id: str, top_k: int = 5) -> list[dict]:
        query_vector = embedding.encode(question)
        return db.search_chunks(query_vector, kb_id, top_k=top_k)

    def build_prompt(self, question: str, chunks: list[dict]) -> str:
        context = "\n\n".join(
            f"[Source {index + 1}]\n{chunk['text']}"
            for index, chunk in enumerate(chunks)
        )
        return PROMPT_TEMPLATE.format(context=context, question=question)

    def ask(self, question: str, kb_id: str, stream: bool = False) -> str:
        if not question.strip():
            raise ValueError("Question cannot be empty.")

        if not ollama_client.is_ollama_running():
            raise RuntimeError(
                "Ollama is not running. Start Ollama and ensure phi3:mini is pulled:\n"
                "  ollama pull phi3:mini"
            )

        chunks = self.search_relevant_chunks(question, kb_id)
        if not chunks:
            return (
                "No indexed content was found in this knowledge base. "
                "Upload PDF documents first."
            )

        prompt = self.build_prompt(question, chunks)
        logger.info("Asking question in KB %s with %d context chunks", kb_id, len(chunks))
        return ollama_client.generate(prompt, stream=stream)

    def ask_stream(self, question: str, kb_id: str):
        if not question.strip():
            raise ValueError("Question cannot be empty.")

        if not ollama_client.is_ollama_running():
            raise RuntimeError(
                "Ollama is not running. Start Ollama and ensure phi3:mini is pulled:\n"
                "  ollama pull phi3:mini"
            )

        chunks = self.search_relevant_chunks(question, kb_id)
        if not chunks:
            yield (
                "No indexed content was found in this knowledge base. "
                "Upload PDF documents first."
            )
            return

        prompt = self.build_prompt(question, chunks)
        yield from ollama_client.generate_stream(prompt)

    def is_ollama_available(self) -> bool:
        return ollama_client.is_ollama_running()

    def shutdown(self) -> None:
        db.close_connection()
