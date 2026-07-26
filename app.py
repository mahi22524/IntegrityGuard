"""IntegrityGuard Streamlit management console."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Allow the application to be launched with ``streamlit run app.py``.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core import alerts
from src.core.monitor import start_background_monitor
from src.core.reports import generate_pdf_report
from src.core.scanner import delete_file, register_file, scan_file
from src.database.database import connect_database, create_tables


st.set_page_config(
    page_title="IntegrityGuard",
    page_icon=":material/security:",
    layout="wide",
)


def fetch_table(query: str) -> pd.DataFrame:
    """Run a read-only query and return its results as a DataFrame."""
    with connect_database() as connection:
        return pd.read_sql_query(query, connection)


def load_status_summary() -> tuple[dict[str, int], int]:
    """Return monitored-file counts by state and the total number of scans."""
    states = {"Safe": 0, "Corrupted": 0, "Missing": 0}
    try:
        counts = fetch_table(
            "SELECT status, COUNT(*) AS count FROM monitored_files GROUP BY status"
        )
        for record in counts.itertuples(index=False):
            if record.status in states:
                states[record.status] = int(record.count)

        scans = fetch_table("SELECT COUNT(*) AS count FROM scan_logs")
        total_scans = int(scans.iloc[0]["count"]) if not scans.empty else 0
        return states, total_scans
    except Exception:
        return states, 0


def initialise_app() -> None:
    """Create the schema and start one monitoring service per Streamlit process."""
    if "integrityguard_initialised" not in st.session_state:
        create_tables()
        start_background_monitor(interval_seconds=10)
        st.session_state.integrityguard_initialised = True

    st.session_state.setdefault("webhook_url", "")


def render_dashboard() -> None:
    st.title("Security dashboard", anchor=False)
    st.caption("File-integrity status for the active endpoint profile.")

    states, total_scans = load_status_summary()
    total_files = sum(states.values())

    with st.container(horizontal=True):
        st.metric("Monitored files", total_files, border=True)
        st.metric("Recorded scans", total_scans, border=True)
        st.metric("Safe files", states["Safe"], border=True)
        st.metric(
            "Integrity alerts",
            states["Corrupted"] + states["Missing"],
            delta="Action needed" if states["Corrupted"] or states["Missing"] else None,
            delta_color="inverse",
            border=True,
        )

    left, right = st.columns(2)
    with left, st.container(border=True):
        st.subheader("File status")
        status_data = pd.DataFrame(
            {"Status": list(states), "Files": list(states.values())}
        )
        st.bar_chart(status_data, x="Status", y="Files")

    with right, st.container(border=True):
        st.subheader("Recent scan activity")
        trend = fetch_table(
            """
            SELECT strftime('%Y-%m-%d %H:%M', scanned_at) AS timestamp,
                   COUNT(*) AS scans
            FROM scan_logs
            GROUP BY timestamp
            ORDER BY timestamp DESC
            LIMIT 10
            """
        )
        if trend.empty:
            st.info("Scan activity will appear here after the first verification.")
        else:
            st.line_chart(trend.sort_values("timestamp"), x="timestamp", y="scans")

    st.subheader("Recent activity")
    recent = fetch_table(
        """
        SELECT sl.scanned_at AS Timestamp, mf.file_path AS File, sl.status AS Status,
               sl.details AS Details
        FROM scan_logs AS sl
        JOIN monitored_files AS mf ON mf.id = sl.file_id
        ORDER BY sl.scanned_at DESC
        LIMIT 10
        """
    )
    if recent.empty:
        st.success("No scan events have been recorded yet.")
    else:
        st.dataframe(recent, hide_index=True)


def render_register_file() -> None:
    st.title("Register a file", anchor=False)
    st.write("Create a SHA-256 baseline for a file that should be monitored.")

    with st.form("register_file_form", border=True):
        file_path = st.text_input(
            "Absolute file path",
            placeholder=r"C:\path\to\important-file.txt",
        )
        submitted = st.form_submit_button("Register file", icon=":material/add:")

    if submitted:
        if not file_path.strip():
            st.error("Enter an absolute path to a file.")
        elif register_file(file_path.strip()):
            st.success("Baseline saved. The file is now being monitored.")
        else:
            st.error("The file could not be registered. Check that the path exists and is a file.")


def render_monitored_files() -> None:
    st.title("Monitored files", anchor=False)
    monitored = fetch_table(
        """
        SELECT id, file_path AS File, status AS Status, last_scanned_at AS 'Last scan'
        FROM monitored_files
        ORDER BY file_path
        """
    )
    if monitored.empty:
        st.info("No files are currently monitored.")
        return

    st.dataframe(monitored.drop(columns="id"), hide_index=True)
    with st.form("remove_file_form", border=True):
        target = st.selectbox("File to remove", monitored["File"].tolist())
        remove = st.form_submit_button("Remove from monitoring", icon=":material/delete:")

    if remove:
        if delete_file(target):
            st.success("The file was removed from monitoring.")
            st.rerun()
        st.error("The file could not be removed.")


def render_scan_file() -> None:
    st.title("Scan a file", anchor=False)
    monitored = fetch_table("SELECT file_path FROM monitored_files ORDER BY file_path")
    if monitored.empty:
        st.info("Register a file before requesting a manual scan.")
        return

    with st.form("manual_scan_form", border=True):
        path = st.selectbox("File to scan", monitored["file_path"].tolist())
        submitted = st.form_submit_button("Run scan", icon=":material/manage_search:")

    if submitted:
        result = scan_file(path)
        status = result.get("status", "Error")
        message = result.get("message", "No scan details were returned.")
        if status == "Safe":
            st.success(message)
        elif status in {"Corrupted", "Missing"}:
            st.error(f"{status}: {message}")
        else:
            st.warning(message)


def render_scan_logs() -> None:
    st.title("Scan logs", anchor=False)
    logs = fetch_table(
        """
        SELECT sl.scanned_at AS Timestamp, mf.file_path AS File, sl.status AS Status,
               sl.details AS Details
        FROM scan_logs AS sl
        JOIN monitored_files AS mf ON mf.id = sl.file_id
        ORDER BY sl.scanned_at DESC
        """
    )
    if logs.empty:
        st.info("No scan logs are available yet.")
        return

    with st.container(horizontal=True):
        st.download_button(
            "Download CSV",
            data=logs.to_csv(index=False).encode("utf-8"),
            file_name="integrityguard-scan-logs.csv",
            mime="text/csv",
            icon=":material/download:",
        )
        st.download_button(
            "Download PDF",
            data=generate_pdf_report(logs, "Integrity verification audit"),
            file_name="integrityguard-scan-logs.pdf",
            mime="application/pdf",
            icon=":material/picture_as_pdf:",
        )
    st.dataframe(logs, hide_index=True)


def render_reports() -> None:
    st.title("Reports", anchor=False)
    states, total_scans = load_status_summary()
    total_files = sum(states.values())
    threats = states["Corrupted"] + states["Missing"]

    with st.container(horizontal=True):
        st.metric("Monitored assets", total_files, border=True)
        st.metric("Total scans", total_scans, border=True)
        st.metric("Open alerts", threats, border=True)

    report = fetch_table(
        """
        SELECT file_path AS File, status AS Status, last_scanned_at AS 'Last scan'
        FROM monitored_files
        ORDER BY file_path
        """
    )
    if report.empty:
        st.info("Register files to generate an executive report.")
        return

    st.download_button(
        "Download executive PDF report",
        data=generate_pdf_report(report, "Executive endpoint protection summary"),
        file_name="integrityguard-executive-report.pdf",
        mime="application/pdf",
        icon=":material/picture_as_pdf:",
    )
    st.dataframe(report, hide_index=True)


initialise_app()

with st.sidebar:
    st.title("IntegrityGuard", anchor=False)
    st.caption("Protect. Detect. Verify.")
    page = st.radio(
        "Navigation",
        ["Dashboard", "Register file", "Monitored files", "Scan file", "Scan logs", "Reports"],
        label_visibility="collapsed",
    )
    st.divider()
    webhook_url = st.text_input(
        "Discord webhook URL",
        value=st.session_state.webhook_url,
        type="password",
        placeholder="https://discord.com/api/webhooks/...",
    )
    st.session_state.webhook_url = webhook_url.strip()
    alerts.DISCORD_WEBHOOK_URL = st.session_state.webhook_url


PAGES = {
    "Dashboard": render_dashboard,
    "Register file": render_register_file,
    "Monitored files": render_monitored_files,
    "Scan file": render_scan_file,
    "Scan logs": render_scan_logs,
    "Reports": render_reports,
}

try:
    PAGES[page]()
except Exception as error:
    st.error("IntegrityGuard could not load this page.")
    st.exception(error)

