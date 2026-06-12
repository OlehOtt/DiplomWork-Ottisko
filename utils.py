"""Utility helpers for file handling and ID generation."""

from __future__ import annotations

import logging
import shutil
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "app.db"


def ensure_data_dirs() -> None:
    """Create application data directories if they do not exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


def generate_id() -> str:
    """Return a new UUID string."""
    return str(uuid.uuid4())


def kb_upload_dir(kb_id: str) -> Path:
    """Return (and create) the upload directory for a knowledge base."""
    path = UPLOADS_DIR / kb_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def copy_upload(kb_id: str, source_path: str | Path) -> Path:
    """Copy an uploaded file into the KB upload directory."""
    source = Path(source_path)
    dest_dir = kb_upload_dir(kb_id)
    dest = dest_dir / source.name

    if dest.exists():
        stem = source.stem
        suffix = source.suffix
        counter = 1
        while dest.exists():
            dest = dest_dir / f"{stem}_{counter}{suffix}"
            counter += 1

    shutil.copy2(source, dest)
    logger.info("Copied upload %s -> %s", source, dest)
    return dest


def safe_delete_path(path: str | Path) -> None:
    """Delete a file if it exists."""
    file_path = Path(path)
    if file_path.is_file():
        file_path.unlink()
        logger.info("Deleted file %s", file_path)
