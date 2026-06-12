"""Singleton wrapper around SentenceTransformer for text embeddings."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM = 384

_model: SentenceTransformer | None = None


def get_model() -> SentenceTransformer:
    """Load and cache the embedding model."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        logger.info("Loading embedding model: %s", MODEL_NAME)
        _model = SentenceTransformer(MODEL_NAME)
        logger.info("Embedding model loaded")
    return _model


def encode(text: str) -> list[float]:
    """Encode text into a 384-dimensional float vector."""
    model = get_model()
    vector = model.encode(text, normalize_embeddings=True)
    return vector.astype(np.float32).tolist()


def encode_batch(texts: list[str]) -> list[list[float]]:
    """Encode multiple texts in one batch."""
    if not texts:
        return []
    model = get_model()
    vectors = model.encode(texts, normalize_embeddings=True)
    return [row.astype(np.float32).tolist() for row in vectors]
