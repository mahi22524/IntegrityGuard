"""SQLite connection handling and schema management for IntegrityGuard.

DB_PATH is a *module-level* variable on purpose: the test suite swaps it
out for a temporary path (``db.DB_PATH = "test_integrity.db"``) before
calling ``create_tables`` / ``connect_database``, so both functions must
read the current value of the global rather than a value captured at
import time.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

# Default production database lives at the project root.
DB_PATH = str(Path(__file__).resolve().parent.parent.parent / "integrity.db")


def connect_database() -> sqlite3.Connection:
    """Open a connection to the current ``DB_PATH``.

    Returns a plain ``sqlite3.Connection`` so callers can use it either
    as a context manager (``with connect_database() as conn:``) or by
    calling ``.close()`` explicitly, as the existing scripts do.
    """
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables() -> None:
    """Create the monitored_files and scan_logs tables if they don't exist."""
    with connect_database() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS monitored_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT UNIQUE NOT NULL,
                file_hash TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Safe',
                last_scanned_at TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS scan_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                details TEXT,
                scanned_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (file_id) REFERENCES monitored_files(id) ON DELETE CASCADE
            )
            """
        )
        connection.commit()
