"""PDF text extraction and chunking utilities."""

from __future__ import annotations

import logging
import re

import fitz

logger = logging.getLogger(__name__)

SENTENCE_ENDINGS = re.compile(r"(?<=[.!?])\s+")


def extract_text(pdf_path: str) -> str:
    """Extract all text from a PDF file."""
    logger.info("Extracting text from %s", pdf_path)
    text_parts: list[str] = []

    with fitz.open(pdf_path) as doc:
        for page in doc:
            page_text = page.get_text("text")
            if page_text.strip():
                text_parts.append(page_text.strip())

    text = "\n\n".join(text_parts)
    logger.info("Extracted %d characters from %s", len(text), pdf_path)
    return text


def chunk_text(text: str, chunk_size: int = 500) -> list[str]:
    """Split text into chunks of roughly `chunk_size` words at sentence boundaries."""
    words = text.split()
    if not words:
        return []

    chunks: list[str] = []
    start = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk_words = words[start:end]
        chunk = " ".join(chunk_words)

        if end < len(words):
            last_period = max(chunk.rfind("."), chunk.rfind("!"), chunk.rfind("?"))
            if last_period > len(chunk) // 3:
                chunk = chunk[: last_period + 1]
                chunk_word_count = len(chunk.split())
                end = start + chunk_word_count

        chunk = chunk.strip()
        if chunk:
            chunks.append(chunk)

        if end <= start:
            end = start + 1
        start = end

    logger.info("Created %d chunks", len(chunks))
    return chunks
