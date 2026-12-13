"""Read-model query tests for dashboard counts and request lifecycle views."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from safe_campus_agent.approvals import ApprovalService  # noqa: E402
from safe_campus_agent.database import initialize_database  # noqa: E402
from safe_campus_agent.execution import ExecutionService  # noqa: E402
from safe_campus_agent.queries import dashboard_counts, get_request_lifecycle, list_requests  # noqa: E402
from safe_campus_agent.requests import RequestService  # noqa: E402


class QueryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "safe_agent.db"
        initialize_database(self.database_path)
        self.requests = RequestService(self.database_path)
        self.approvals = ApprovalService(self.database_path)
        self.execution = ExecutionService(self.database_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_empty_dashboard_counts_are_zero(self) -> None:
        self.assertEqual(
            dashboard_counts(self.database_path),
            {"submitted": 0, "pending_approvals": 0, "approved_actions": 0, "rejected_requests": 0, "failed_executions": 0},
        )

    def test_dashboard_and_lifecycle_queries_read_sqlite_records(self) -> None:
        ticket = self.requests.submit("Sample Student", "ticket", "Campus Wi-Fi network issue in the library")
        pending = self.requests.submit("Sample Student", "appointment", "Appointment request to meet academic advisor next week")
        self.approvals.approve(ticket.request_id, "Demo Reviewer", "Reviewed")
        self.execution.execute(ticket.request_id)
        self.approvals.reject(pending.request_id, "Demo Reviewer", "Declined for demo")

        counts = dashboard_counts(self.database_path)
        self.assertEqual(counts, {"submitted": 2, "pending_approvals": 0, "approved_actions": 1, "rejected_requests": 1, "failed_executions": 0})
        self.assertEqual(len(list_requests(self.database_path)), 2)
        self.assertEqual(list_requests(self.database_path, "pending_approval"), [])
        lifecycle = get_request_lifecycle(self.database_path, ticket.request_id)
        self.assertEqual(lifecycle["request"]["status"], "completed")
        self.assertEqual(lifecycle["approvals"][0]["decision"], "approve")
        self.assertIn("SUCCESS:", lifecycle["actions"][0]["action_result"])
        self.assertIsNotNone(lifecycle["ticket"])
        self.assertIsNone(get_request_lifecycle(self.database_path, 999999))


if __name__ == "__main__":
    unittest.main()
