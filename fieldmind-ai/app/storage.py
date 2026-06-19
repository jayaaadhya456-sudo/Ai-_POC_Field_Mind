"""Object storage (05-DB · object store). Local-disk implementation for the POC; the design
calls for S3-compatible MinIO. Swapping to MinIO/S3 changes only this module — callers keep
using `save_bytes` / `save_data_url` and the returned `/files/...` URL.
"""
from __future__ import annotations

import base64
import uuid
from pathlib import Path

STORAGE_DIR = Path(__file__).resolve().parent.parent / "storage"


def _ensure(subdir: str) -> Path:
    d = STORAGE_DIR / subdir
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_bytes(data: bytes, ext: str = "bin", subdir: str = "attachments") -> str:
    name = f"{uuid.uuid4().hex}.{ext.lstrip('.')}"
    (_ensure(subdir) / name).write_bytes(data)
    return f"/files/{subdir}/{name}"


def save_data_url(data_url: str, subdir: str = "signatures") -> str | None:
    """Persist a base64 data: URL (e.g. a canvas signature) and return its served URL."""
    if not data_url or "," not in data_url:
        return None
    header, b64 = data_url.split(",", 1)
    ext = "png"
    if "image/" in header:
        ext = header.split("image/", 1)[1].split(";")[0] or "png"
    try:
        return save_bytes(base64.b64decode(b64), ext, subdir)
    except Exception:
        return None
