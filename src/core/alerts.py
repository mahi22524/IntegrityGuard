"""Discord webhook notifications for integrity events.

``DISCORD_WEBHOOK_URL`` is mutated directly by the Streamlit UI
(``alerts.DISCORD_WEBHOOK_URL = ...``), so ``send_alert`` must read the
module attribute at call time rather than capturing it as a default
argument.
"""

from __future__ import annotations

import requests

DISCORD_WEBHOOK_URL = ""


def send_alert(file_path: str, status: str, message: str) -> bool:
    """Post an alert to the configured Discord webhook, if any is set."""
    if not DISCORD_WEBHOOK_URL:
        return False

    payload = {
        "content": (
            f":rotating_light: **IntegrityGuard Alert**\n"
            f"**File:** `{file_path}`\n"
            f"**Status:** {status}\n"
            f"**Details:** {message}"
        )
    }
    try:
        response = requests.post(DISCORD_WEBHOOK_URL, json=payload, timeout=5)
        return response.ok
    except requests.RequestException:
        return False
