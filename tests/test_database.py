"""Database foundation tests; use isolated temporary SQLite files."""

from __future__ import annotations

import sys
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from safe_campus_agent.database import connect, initialize_database  # noqa: E402


@contextmanager
def opened_database(path: Path) -> Iterator[sqlite3.Connection]:
    """Commit/roll back and always close SQLite handles (required on Windows)."""
    connection = connect(path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


EXPECTED_COLUMNS = {
    "action_requests": ["request_id", "requester_name", "action_type", "request_details", "status", "created_at"],
    "approval_log": ["approval_id", "request_id", "reviewer", "decision", "comments", "decision_time"],
    "action_log": ["action_id", "request_id", "action_result", "executed_at"],
}


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "safe_agent.db"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_required_tables_and_columns(self) -> None:
        initialize_database(self.database_path)
        with opened_database(self.database_path) as connection:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                )
            }
            self.assertTrue(set(EXPECTED_COLUMNS).issubset(tables))
            for table, expected in EXPECTED_COLUMNS.items():
                actual = [row[1] for row in connection.execute(f"PRAGMA table_info({table})")]
                self.assertEqual(actual, expected)

    def test_reinitialization_preserves_existing_records(self) -> None:
        initialize_database(self.database_path)
        with opened_database(self.database_path) as connection:
            connection.execute(
                "INSERT INTO action_requests (requester_name, action_type, request_details) VALUES (?, ?, ?)",
                ("Sample Student", "email_draft", "Draft a fictional event email"),
            )
        initialize_database(self.database_path)
        with opened_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM action_requests").fetchone()[0], 1)

    def test_records_persist_and_relationships_are_enforced(self) -> None:
        initialize_database(self.database_path)
        with opened_database(self.database_path) as connection:
            cursor = connection.execute(
                "INSERT INTO action_requests (requester_name, action_type, request_details, status) "
                "VALUES (?, ?, ?, ?)",
                ("Sample Student", "ticket", "Fictional Wi-Fi access issue", "pending_approval"),
            )
            request_id = cursor.lastrowid
            connection.execute(
                "INSERT INTO approval_log (request_id, reviewer, decision, comments) VALUES (?, ?, ?, ?)",
                (request_id, "Demo Reviewer", "approve", "Approved for simulated execution"),
            )
            connection.execute(
                "INSERT INTO action_log (request_id, action_result) VALUES (?, ?)",
                (request_id, "Simulated success: fictional ticket record created"),
            )

        with opened_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM approval_log WHERE request_id = ?", (request_id,)).fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM action_log WHERE request_id = ?", (request_id,)).fetchone()[0], 1)
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "INSERT INTO approval_log (request_id, reviewer, decision) VALUES (?, ?, ?)",
                    (999999, "Demo Reviewer", "approve"),
                )


if __name__ == "__main__":
    unittest.main()
