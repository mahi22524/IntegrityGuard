"""Streaming SHA-256 hashing so large files never need to be fully
loaded into memory."""

from __future__ import annotations

import hashlib

CHUNK_SIZE = 4096


def calculate_hash(file_path: str) -> str:
    """Return the SHA-256 hex digest of ``file_path``, or "" if it can't be read."""
    sha256 = hashlib.sha256()
    try:
        with open(file_path, "rb") as handle:
            for chunk in iter(lambda: handle.read(CHUNK_SIZE), b""):
                sha256.update(chunk)
    except (FileNotFoundError, IsADirectoryError, PermissionError, OSError):
        return ""
    return sha256.hexdigest()
