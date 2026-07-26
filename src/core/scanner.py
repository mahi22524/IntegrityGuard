"""Core baseline-registration and tamper-detection logic."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.core import alerts
from src.core.hash_engine import calculate_hash
from src.database.database import connect_database


def calculate_sha256(file_path: str) -> str:
    """Thin wrapper kept for backwards-compatible imports/tests."""
    return calculate_hash(file_path)


def _now() -> str:
    return datetime.now().isoformat(sep=" ", timespec="seconds")


def register_file(file_path: str) -> bool:
    """Create (or refresh) a SHA-256 baseline for ``file_path``."""
    path = Path(file_path)
    if not path.is_file():
        return False

    resolved = str(path.resolve())
    file_hash = calculate_sha256(resolved)
    if not file_hash:
        return False

    try:
        with connect_database() as connection:
            cursor = connection.cursor()
            cursor.execute(
                """
                INSERT INTO monitored_files (file_path, file_hash, status, last_scanned_at)
                VALUES (?, ?, 'Safe', ?)
                ON CONFLICT(file_path) DO UPDATE SET
                    file_hash = excluded.file_hash,
                    status = 'Safe',
                    last_scanned_at = excluded.last_scanned_at
                """,
                (resolved, file_hash, _now()),
            )
            connection.commit()
        return True
    except Exception:
        return False


def delete_file(file_path: str) -> bool:
    """Remove ``file_path`` from monitoring. Accepts absolute or relative paths."""
    resolved = str(Path(file_path).resolve())
    try:
        with connect_database() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM monitored_files WHERE file_path = ? OR file_path = ?",
                (resolved, file_path),
            )
            connection.commit()
            return cursor.rowcount > 0
    except Exception:
        return False


def scan_file(file_path: str) -> dict:
    """Verify a monitored file against its stored baseline hash.

    Returns a dict with ``status`` (Safe/Corrupted/Missing/Error) and a
    human-readable ``message``.
    """
    resolved = str(Path(file_path).resolve())

    with connect_database() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, file_hash FROM monitored_files WHERE file_path = ?",
            (resolved,),
        )
        row = cursor.fetchone()

        if row is None:
            return {
                "status": "Error",
                "message": "File is not registered for monitoring.",
            }

        file_id, baseline_hash = row[0], row[1]

        if not Path(resolved).is_file():
            status, message = "Missing", "File is missing from its expected location!"
        else:
            current_hash = calculate_sha256(resolved)
            if current_hash == baseline_hash:
                status, message = "Safe", "File integrity verified. No changes detected."
            else:
                status, message = "Corrupted", "File modification detected!"

        cursor.execute(
            "UPDATE monitored_files SET status = ?, last_scanned_at = ? WHERE id = ?",
            (status, _now(), file_id),
        )
        cursor.execute(
            "INSERT INTO scan_logs (file_id, status, details, scanned_at) VALUES (?, ?, ?, ?)",
            (file_id, status, message, _now()),
        )
        connection.commit()

    if status in {"Corrupted", "Missing"}:
        try:
            alerts.send_alert(resolved, status, message)
        except Exception:
            pass

    return {"status": status, "message": message}
