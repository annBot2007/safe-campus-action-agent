"""SQLite schema and initialization for the Safe Campus Action Agent."""

from __future__ import annotations

import sqlite3
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS action_requests (
    request_id INTEGER PRIMARY KEY AUTOINCREMENT,
    requester_name TEXT NOT NULL CHECK (length(trim(requester_name)) BETWEEN 1 AND 100),
    action_type TEXT NOT NULL CHECK (length(trim(action_type)) BETWEEN 1 AND 50),
    request_details TEXT NOT NULL CHECK (length(trim(request_details)) > 0),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'pending_approval', 'approved', 'rejected', 'completed', 'failed')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS approval_log (
    approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL,
    reviewer TEXT NOT NULL CHECK (length(trim(reviewer)) BETWEEN 1 AND 100),
    decision TEXT NOT NULL CHECK (decision IN ('approve', 'edit', 'reject')),
    comments TEXT NOT NULL DEFAULT '',
    decision_time TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (request_id) REFERENCES action_requests(request_id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS action_log (
    action_id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL,
    action_result TEXT NOT NULL CHECK (length(trim(action_result)) > 0),
    executed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (request_id) REFERENCES action_requests(request_id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_approval_log_request_id ON approval_log(request_id);
CREATE INDEX IF NOT EXISTS idx_action_log_request_id ON action_log(request_id);

-- Additive application tables; the three specification-required tables above remain unchanged.
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL UNIQUE,
    ticket_reference TEXT NOT NULL UNIQUE,
    requester_name TEXT NOT NULL,
    issue_details TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (request_id) REFERENCES action_requests(request_id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS appointments (
    appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL UNIQUE,
    requester_name TEXT NOT NULL,
    appointment_details TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (request_id) REFERENCES action_requests(request_id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_tickets_request_id ON tickets(request_id);
CREATE INDEX IF NOT EXISTS idx_appointments_request_id ON appointments(request_id);

-- UI form token makes a single submission idempotent across Streamlit reruns.
CREATE TABLE IF NOT EXISTS submission_keys (
    idempotency_key TEXT PRIMARY KEY CHECK (length(trim(idempotency_key)) BETWEEN 1 AND 80),
    request_id INTEGER NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (request_id) REFERENCES action_requests(request_id) ON UPDATE CASCADE ON DELETE RESTRICT
);

-- Captures exactly which action a reviewer approved; execution compares this snapshot to current data.
CREATE TABLE IF NOT EXISTS approval_snapshots (
    approval_id INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL,
    action_type TEXT NOT NULL,
    request_details TEXT NOT NULL,
    recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (approval_id) REFERENCES approval_log(approval_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (request_id) REFERENCES action_requests(request_id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_approval_snapshots_request_id ON approval_snapshots(request_id);
"""


def initialize_database(database_path: str | Path) -> Path:
    """Create the required tables if absent; never delete existing records."""
    path = Path(database_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        with connection:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript(SCHEMA)
    finally:
        connection.close()
    return path


def connect(database_path: str | Path) -> sqlite3.Connection:
    """Open a database connection with foreign-key enforcement enabled."""
    connection = sqlite3.connect(Path(database_path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection
