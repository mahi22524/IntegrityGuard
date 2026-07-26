# 🛡️ IntegrityGuard - Desktop File Integrity Monitor (FIM)

IntegrityGuard is a Python-based Desktop File Integrity Monitoring (FIM) system designed to protect critical operating system files, sensitive documents, and application configurations from unauthorized alterations or tampering events. 

By mapping and cataloging assets against cryptographic baselines, the platform flags variations in real-time, providing explicit audit logging parameters and professional PDF/CSV forensic reports.

---

## 🏗️ Architectural Topology & Folder Structure

The application strictly follows a modular, separated tiered architecture design pattern ensuring backend computational functions are isolated away from the interactive presentation views.

```text
IntegrityGuard/
├── assets/                  # Graphics and operational metadata
├── reports/                 # Stored historical output structures
├── snapshots/               # Cryptographic baselines
├── src/
│   ├── core/
│   │   ├── monitor.py       # Threaded multi-worker background automated engine
│   │   ├── reports.py       # ReportLab PDF design and formatting processing framework
│   │   └── scanner.py       # Core SHA-256 chunked hashing validator logic
│   └── database/
│       └── database.py      # SQLite thread-safe transactional execution engine
├── tests/
│   ├── __init__.py          # Python namespace package declaration mapping
│   └── test_scanner.py      # Automated unit testing suite matrix
├── ui/
│   └── app.py               # Advanced Plotly analytics SOC web dashboard views
├── integrity.db             # Local relational data repository instance
└── README.md                # Systems architecture documentation
```

---

## ⚡ Core Security & Implementation Engineering Highlights

### 1. High-Performance Hashing Control Engine
Rather than reading files entirely into system memory (which risks denial-of-service memory exhaustions when targeting massive operating system logs), the hashing processor consumes data streams in isolated **4096-byte chunk segments**, iteratively updating an active `hashlib.sha256()` hashing state context.

### 2. Multi-Threaded Concurrency Pipeline
To eliminate dashboard interface stutter, the platform spins up a standalone continuous **Daemon Worker Thread** via `threading.Thread`. This process sleeps for a customizable duration, wakes to complete non-blocking SQLite operations, and commits live status metrics concurrently without service drops.

### 3. Isolated Mock Unit Testing Contexts
The test pipeline implements automated pre-test and post-test setup-teardown sweeps (`setUp`/`tearDown`). This safely spins up isolated temporary test-oriented database schemas (`test_integrity.db`), dynamically exercises the tracking logic, verifies compliance via `unittest`, and sweeps configurations cleanly from disk arrays to prevent file system clutter.

---

## 📦 Local Installation & Deployment Guide

Follow these sequential instructions to install, initialize, and deploy the system layout within a localized system sandbox context:

### 1. Clone the Target Application Directory Context
```bash
git clone https://github.com
cd IntegrityGuard
```

### 2. Configure a Isolated Python Virtual Environment
```bash
python -m venv .venv
# Activate on Windows systems environment configurations:
.venv\Scripts\Activate.ps1
```

### 3. Install Vendor Package Module Dependencies
```bash
pip install streamlit pandas plotly reportlab
```

### 4. Execute the System Validation Tests Matrix
```bash
python -m unittest discover -s tests -p "test_*.py"
```

### 5. Launch the Security Operation Center Web Framework
```bash
streamlit run ui/app.py
```

---

## 📑 Sample Forensic System Report Layout
When triggering an export operation, the core rendering pipeline dynamically creates professional document tables tracking:
* Complete absolute targeting machine system path specifications
* Cryptographic signature parameters matching baseline configurations
* ISO-8601 formatted timestamp verification checkpoints
* Direct operational results state mappings (`Safe`, `Corrupted`, `Missing`)

---
### 🛠️ Developed By:
* **Your Name** - B.Tech 3rd Year Cyber Security Student 
* Project built to demonstrate robust skills in Secure Code Execution, Applied Cryptography, Relational DB Engineering, and Software Architecture.
