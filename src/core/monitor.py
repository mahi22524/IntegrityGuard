"""Background daemon thread that periodically re-scans every monitored file."""

from __future__ import annotations

import threading
import time

from src.core.scanner import scan_file
from src.database.database import connect_database

_monitor_started = False
_monitor_lock = threading.Lock()


def _monitor_loop(interval_seconds: int) -> None:
    while True:
        try:
            with connect_database() as connection:
                cursor = connection.cursor()
                cursor.execute("SELECT file_path FROM monitored_files")
                paths = [row[0] for row in cursor.fetchall()]

            for path in paths:
                scan_file(path)
        except Exception:
            # A single failed scan cycle should never kill the monitor thread.
            pass

        time.sleep(interval_seconds)


def start_background_monitor(interval_seconds: int = 10) -> None:
    """Start the monitor thread once per process (idempotent, thread-safe)."""
    global _monitor_started
    with _monitor_lock:
        if _monitor_started:
            return
        thread = threading.Thread(
            target=_monitor_loop, args=(interval_seconds,), daemon=True
        )
        thread.start()
        _monitor_started = True
