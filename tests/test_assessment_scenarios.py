"""End-to-end acceptance coverage for the five assessed sample scenarios."""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from safe_campus_agent.approvals import ApprovalService  # noqa: E402
from safe_campus_agent.database import connect, initialize_database  # noqa: E402
from safe_campus_agent.execution import ExecutionService  # noqa: E402
from safe_campus_agent.requests import RequestService  # noqa: E402
from safe_campus_agent.validation import RequestValidationError  # noqa: E402


@contextmanager
def opened_database(path: Path) -> Iterator[sqlite3.Connection]:
    connection = connect(path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


class AssessmentScenarioTests(unittest.TestCase):
    def test_five_required_scenarios_persist_consistent_lifecycles(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "safe_agent.db"
            initialize_database(database_path)
            requests = RequestService(database_path)
            approvals = ApprovalService(database_path)
            execution = ExecutionService(database_path)

            # 1. Low-risk draft is generated in mock mode and persisted without execution.
            draft = requests.submit(
                "Sample Student", "email_draft", "Draft an email to the campus office about library hours"
            )
            self.assertEqual(draft.risk.level, "Low")
            self.assertEqual(draft.draft_mode, "MOCK DRAFT MODE")
            self.assertIsNotNone(draft.draft)

            # 2. A ticket remains pending, then approval authorizes one local SQLite record.
            ticket = requests.submit("Sample Student", "ticket", "Campus Wi-Fi network issue in the library")
            self.assertEqual(ticket.status, "pending_approval")
            self.assertFalse(execution.execute(ticket.request_id).success)
            approvals.approve(ticket.request_id, "Demo Reviewer", "Reviewed the campus issue")
            ticket_result = execution.execute(ticket.request_id)
            self.assertTrue(ticket_result.success)
            self.assertIsNotNone(execution.get_ticket(ticket.request_id))

            # 3. Out-of-scope content is rejected and does not create a row.
            with self.assertRaises(RequestValidationError):
                requests.submit("Sample Student", "ticket", "Tell me a joke about pizza")

            # 4. A rejected approval is persistent and the backend refuses execution.
            rejected = requests.submit("Sample Student", "ticket", "Campus printer issue in the library")
            approvals.reject(rejected.request_id, "Demo Reviewer", "Out of scope for the demonstration")
            blocked = execution.execute(rejected.request_id)
            self.assertFalse(blocked.success)
            self.assertIsNone(execution.get_ticket(rejected.request_id))

            # 5. A simulated tool exception is reported and audited, with no ticket created.
            failed = requests.submit("Sample Student", "ticket", "Campus network issue in the study hall")
            approvals.approve(failed.request_id, "Demo Reviewer")

            def simulated_failure(_action: str) -> None:
                raise RuntimeError("simulated outage")

            failure_result = ExecutionService(database_path, before_execute=simulated_failure).execute(failed.request_id)
            self.assertFalse(failure_result.success)
            self.assertIn("No success is claimed", failure_result.message)
            self.assertIsNone(execution.get_ticket(failed.request_id))

            # Verify persisted lifecycle consistency from fresh connections.
            with opened_database(database_path) as connection:
                self.assertEqual(connection.execute("SELECT status FROM action_requests WHERE request_id = ?", (draft.request_id,)).fetchone()[0], "pending")
                self.assertEqual(connection.execute("SELECT status FROM action_requests WHERE request_id = ?", (ticket.request_id,)).fetchone()[0], "completed")
                self.assertEqual(connection.execute("SELECT decision FROM approval_log WHERE request_id = ?", (ticket.request_id,)).fetchone()[0], "approve")
                self.assertEqual(connection.execute("SELECT status FROM action_requests WHERE request_id = ?", (rejected.request_id,)).fetchone()[0], "rejected")
                self.assertEqual(connection.execute("SELECT decision FROM approval_log WHERE request_id = ?", (rejected.request_id,)).fetchone()[0], "reject")
                self.assertEqual(connection.execute("SELECT status FROM action_requests WHERE request_id = ?", (failed.request_id,)).fetchone()[0], "failed")
                failed_log = connection.execute("SELECT action_result FROM action_log WHERE request_id = ?", (failed.request_id,)).fetchone()[0]
                self.assertIn("FAILED:", failed_log)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM tickets WHERE request_id = ?", (failed.request_id,)).fetchone()[0], 0)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM action_requests").fetchone()[0], 4)


if __name__ == "__main__":
    unittest.main()
