"""Safety and service workflow tests using isolated SQLite databases."""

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

from safe_campus_agent.approvals import ApprovalError, ApprovalService  # noqa: E402
from safe_campus_agent.database import connect, initialize_database  # noqa: E402
from safe_campus_agent.drafts import DraftService  # noqa: E402
from safe_campus_agent.execution import ExecutionService  # noqa: E402
from safe_campus_agent.requests import RequestService  # noqa: E402
from safe_campus_agent.risk import classify_risk  # noqa: E402
from safe_campus_agent.validation import RequestValidationError, validate_request  # noqa: E402


@contextmanager
def opened_database(path: Path) -> Iterator[sqlite3.Connection]:
    connection = connect(path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


class ServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "safe_agent.db"
        initialize_database(self.database_path)
        self.requests = RequestService(self.database_path)
        self.approvals = ApprovalService(self.database_path)
        self.execution = ExecutionService(self.database_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def submit_ticket(self) -> int:
        result = self.requests.submit("Sample Student", "ticket", "Campus Wi-Fi network issue in the library")
        return result.request_id

    def status(self, request_id: int) -> str:
        with opened_database(self.database_path) as connection:
            return connection.execute("SELECT status FROM action_requests WHERE request_id = ?", (request_id,)).fetchone()[0]

    def test_low_risk_email_draft_generation_is_labeled_mock(self) -> None:
        result = self.requests.submit("Sample Student", "email_draft", "Draft an email asking the campus office about library hours")
        self.assertEqual(result.risk.level, "Low")
        self.assertFalse(result.risk.approval_required)
        self.assertEqual(result.status, "pending")
        self.assertEqual(result.draft_mode, "MOCK DRAFT MODE")
        self.assertIn("Subject:", result.draft or "")
        self.assertFalse(self.execution.get_action_log(result.request_id))

    def test_submission_idempotency_key_deduplicates_repeated_form_submit(self) -> None:
        first = self.requests.submit(
            "Sample Student", "ticket", "Campus Wi-Fi network issue in the library", idempotency_key="session-form-001"
        )
        second = self.requests.submit(
            "Sample Student", "ticket", "Campus Wi-Fi network issue in the library", idempotency_key="session-form-001"
        )
        self.assertTrue(first.created)
        self.assertFalse(second.created)
        self.assertEqual(first.request_id, second.request_id)
        with opened_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM action_requests").fetchone()[0], 1)

    def test_risk_rules_are_high_for_official_actions(self) -> None:
        for action in ("ticket", "appointment", "email_send"):
            with self.subTest(action=action):
                result = classify_risk(action)
                self.assertEqual(result.level, "High")
                self.assertTrue(result.approval_required)
                self.assertTrue(result.rationale)

    def test_high_risk_ticket_waits_for_approval(self) -> None:
        request_id = self.submit_ticket()
        self.assertEqual(self.status(request_id), "pending_approval")
        self.assertIsNone(self.execution.get_ticket(request_id))

    def test_execution_blocked_before_approval_direct_backend_call(self) -> None:
        request_id = self.submit_ticket()
        result = self.execution.execute(request_id)
        self.assertFalse(result.success)
        self.assertIn("approval is required", result.message)
        self.assertIn("BLOCKED:", self.execution.get_action_log(request_id)[0]["action_result"])
        self.assertIsNone(self.execution.get_ticket(request_id))
        self.assertEqual(self.status(request_id), "pending_approval")

    def test_approved_ticket_is_persisted_and_retrievable(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.approve(request_id, "Demo Reviewer", "Approved for local demonstration")
        result = self.execution.execute(request_id)
        self.assertTrue(result.success, result.message)
        ticket = self.execution.get_ticket(request_id)
        self.assertIsNotNone(ticket)
        self.assertEqual(ticket["request_id"], request_id)
        self.assertEqual(ticket["ticket_reference"], result.record_reference)
        self.assertEqual(self.status(request_id), "completed")

    def test_rejection_is_logged_and_prevents_execution(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.reject(request_id, "Demo Reviewer", "Not authorized for this demo")
        self.assertEqual(self.status(request_id), "rejected")
        blocked = self.execution.execute(request_id)
        self.assertFalse(blocked.success)
        self.assertIn("rejected", blocked.message)
        self.assertIsNone(self.execution.get_ticket(request_id))
        with opened_database(self.database_path) as connection:
            decision = connection.execute("SELECT decision FROM approval_log WHERE request_id = ?", (request_id,)).fetchone()[0]
        self.assertEqual(decision, "reject")

    def test_rejected_latest_decision_cannot_be_bypassed_by_stale_approved_status(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.reject(request_id, "Demo Reviewer", "Rejected")
        # Simulate a stale/corrupt status value; the execution gate must also inspect the review log.
        with opened_database(self.database_path) as connection:
            connection.execute("UPDATE action_requests SET status = 'approved' WHERE request_id = ?", (request_id,))
        result = self.execution.execute(request_id)
        self.assertFalse(result.success)
        self.assertIn("latest reviewer decision", result.message)
        self.assertEqual(self.status(request_id), "rejected")
        self.assertIsNone(self.execution.get_ticket(request_id))

    def test_invalid_approval_transitions_do_not_add_decisions(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.approve(request_id, "Demo Reviewer")
        with self.assertRaises(ApprovalError):
            self.approvals.approve(request_id, "Demo Reviewer")
        with self.assertRaises(ApprovalError):
            self.approvals.reject(request_id, "Demo Reviewer")
        with opened_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM approval_log WHERE request_id = ?", (request_id,)).fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM approval_snapshots WHERE request_id = ?", (request_id,)).fetchone()[0], 1)

    def test_approval_fields_reject_sensitive_values(self) -> None:
        request_id = self.submit_ticket()
        with self.assertRaises(ApprovalError):
            self.approvals.approve(request_id, "Demo Reviewer", "API key is sk-abcdefghijklmnop")
        with self.assertRaises(ApprovalError):
            self.approvals.approve(request_id, "password is hunter22")
        self.assertEqual(self.status(request_id), "pending_approval")
        with opened_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM approval_log WHERE request_id = ?", (request_id,)).fetchone()[0], 0)

    def test_approval_snapshot_failure_rolls_back_decision_and_status(self) -> None:
        request_id = self.submit_ticket()
        with opened_database(self.database_path) as connection:
            connection.execute(
                "CREATE TRIGGER fail_approval_snapshot BEFORE INSERT ON approval_snapshots "
                "BEGIN SELECT RAISE(ABORT, 'simulated snapshot failure'); END"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.approvals.approve(request_id, "Demo Reviewer")
        self.assertEqual(self.status(request_id), "pending_approval")
        with opened_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM approval_log WHERE request_id = ?", (request_id,)).fetchone()[0], 0)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM approval_snapshots WHERE request_id = ?", (request_id,)).fetchone()[0], 0)

    def test_approval_service_rejects_a_stale_queue_version(self) -> None:
        request_id = self.submit_ticket()
        with opened_database(self.database_path) as connection:
            current = connection.execute("SELECT action_type, request_details FROM action_requests WHERE request_id = ?", (request_id,)).fetchone()
            connection.execute("UPDATE action_requests SET request_details = ? WHERE request_id = ?", ("Campus Wi-Fi issue in a different building", request_id))
        with self.assertRaises(ApprovalError):
            self.approvals.approve(
                request_id,
                "Demo Reviewer",
                expected_action_type=current["action_type"],
                expected_details=current["request_details"],
            )
        self.assertEqual(self.status(request_id), "pending_approval")
        with opened_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM approval_log WHERE request_id = ?", (request_id,)).fetchone()[0], 0)

    def test_execution_detects_direct_change_after_approval_and_requires_fresh_review(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.approve(request_id, "Demo Reviewer")
        with opened_database(self.database_path) as connection:
            connection.execute("UPDATE action_requests SET request_details = ? WHERE request_id = ?", ("Campus Wi-Fi issue in the engineering lab", request_id))

        stale = self.execution.execute(request_id)
        self.assertFalse(stale.success)
        self.assertIn("approved action changed", stale.message)
        self.assertEqual(self.status(request_id), "pending_approval")
        self.assertIsNone(self.execution.get_ticket(request_id))

        self.approvals.approve(request_id, "Demo Reviewer", "Reviewed changed details")
        fresh = self.execution.execute(request_id)
        self.assertTrue(fresh.success, fresh.message)
        self.assertEqual(self.execution.get_ticket(request_id)["issue_details"], "Campus Wi-Fi issue in the engineering lab")

    def test_edit_after_approval_invalidates_previous_approval(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.approve(request_id, "Demo Reviewer")
        self.approvals.edit(request_id, "Demo Reviewer", "Campus Wi-Fi network issue in the engineering lab", "Clarified location")
        self.assertEqual(self.status(request_id), "pending_approval")
        blocked = self.execution.execute(request_id)
        self.assertFalse(blocked.success)
        self.assertIn("approval is required", blocked.message)
        self.assertIsNone(self.execution.get_ticket(request_id))
        with opened_database(self.database_path) as connection:
            decisions = [row[0] for row in connection.execute("SELECT decision FROM approval_log WHERE request_id = ? ORDER BY approval_id", (request_id,))]
        self.assertEqual(decisions, ["approve", "edit"])

    def test_non_material_edit_does_not_invalidate_matching_approval(self) -> None:
        request_id = self.submit_ticket()
        details = "Campus Wi-Fi network issue in the library"
        self.approvals.approve(request_id, "Demo Reviewer")
        self.approvals.edit(request_id, "Demo Reviewer", details, "No material change")
        self.assertEqual(self.status(request_id), "approved")
        result = self.execution.execute(request_id)
        self.assertTrue(result.success, result.message)

    def test_duplicate_execution_is_blocked_and_ticket_is_not_duplicated(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.approve(request_id, "Demo Reviewer")
        first = self.execution.execute(request_id)
        second = self.execution.execute(request_id)
        self.assertTrue(first.success)
        self.assertFalse(second.success)
        self.assertIn("Duplicate execution prevented", second.message)
        self.assertEqual(len(self.execution.get_action_log(request_id)), 2)
        with opened_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM tickets WHERE request_id = ?", (request_id,)).fetchone()[0], 1)

    def test_simulated_tool_failure_is_audited_honestly(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.approve(request_id, "Demo Reviewer")

        def fail(_action: str) -> None:
            raise RuntimeError("simulated tool failure")

        failing_execution = ExecutionService(self.database_path, before_execute=fail)
        result = failing_execution.execute(request_id)
        self.assertFalse(result.success)
        self.assertIn("No success is claimed", result.message)
        self.assertIn("FAILED:", failing_execution.get_action_log(request_id)[0]["action_result"])
        self.assertEqual(self.status(request_id), "failed")
        self.assertIsNone(failing_execution.get_ticket(request_id))
        repeated = failing_execution.execute(request_id)
        self.assertFalse(repeated.success)
        self.assertIn("Duplicate execution prevented", repeated.message)
        self.assertEqual(len(failing_execution.get_action_log(request_id)), 2)

    def test_ticket_database_failure_rolls_back_record_and_audits_failure(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.approve(request_id, "Demo Reviewer")
        with opened_database(self.database_path) as connection:
            connection.execute(
                "CREATE TRIGGER fail_ticket_insert BEFORE INSERT ON tickets "
                "BEGIN SELECT RAISE(ABORT, 'simulated database write failure'); END"
            )
        result = self.execution.execute(request_id)
        self.assertFalse(result.success)
        self.assertIn("FAILED:", result.message)
        self.assertEqual(self.status(request_id), "failed")
        self.assertIsNone(self.execution.get_ticket(request_id))
        self.assertIn("FAILED:", self.execution.get_action_log(request_id)[0]["action_result"])

    def test_success_audit_failure_rolls_back_ticket_and_records_failure(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.approve(request_id, "Demo Reviewer")
        with opened_database(self.database_path) as connection:
            connection.execute(
                "CREATE TRIGGER fail_success_audit BEFORE INSERT ON action_log "
                "WHEN NEW.action_result LIKE 'SUCCESS:%' "
                "BEGIN SELECT RAISE(ABORT, 'simulated audit write failure'); END"
            )
        result = self.execution.execute(request_id)
        self.assertFalse(result.success)
        self.assertEqual(self.status(request_id), "failed")
        self.assertIsNone(self.execution.get_ticket(request_id))
        self.assertEqual(len(self.execution.get_action_log(request_id)), 1)
        self.assertIn("FAILED:", self.execution.get_action_log(request_id)[0]["action_result"])

    def test_unavailable_audit_table_cannot_leave_a_successful_ticket(self) -> None:
        request_id = self.submit_ticket()
        self.approvals.approve(request_id, "Demo Reviewer")
        with opened_database(self.database_path) as connection:
            connection.execute(
                "CREATE TRIGGER fail_all_action_audits BEFORE INSERT ON action_log "
                "BEGIN SELECT RAISE(ABORT, 'simulated audit database failure'); END"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.execution.execute(request_id)
        self.assertEqual(self.status(request_id), "approved")
        self.assertIsNone(self.execution.get_ticket(request_id))

    def test_appointment_is_created_only_after_approval(self) -> None:
        result = self.requests.submit("Sample Student", "appointment", "Request an appointment with the academic advisor next week")
        self.assertIsNone(self.execution.get_appointment(result.request_id))
        blocked = self.execution.execute(result.request_id)
        self.assertFalse(blocked.success)
        self.approvals.approve(result.request_id, "Demo Reviewer")
        success = self.execution.execute(result.request_id)
        self.assertTrue(success.success)
        self.assertEqual(self.execution.get_appointment(result.request_id)["request_id"], result.request_id)

    def test_simulated_failure_never_creates_appointment_record(self) -> None:
        request = self.requests.submit("Sample Student", "appointment", "Meet academic advisor about course planning")
        self.approvals.approve(request.request_id, "Demo Reviewer")

        def fail(_action: str) -> None:
            raise RuntimeError("simulated failure")

        result = ExecutionService(self.database_path, before_execute=fail).execute(request.request_id)
        self.assertFalse(result.success)
        self.assertIsNone(self.execution.get_appointment(request.request_id))
        self.assertIn("FAILED:", self.execution.get_action_log(request.request_id)[0]["action_result"])

    def test_mock_email_adapter_does_not_claim_delivery(self) -> None:
        result = self.requests.submit("Sample Student", "email_send", "Send an email message to the campus office about library hours")
        self.approvals.approve(result.request_id, "Demo Reviewer")
        execution = self.execution.execute(result.request_id)
        self.assertTrue(execution.success)
        self.assertIn("no email was sent", execution.message)
        self.assertIn("MOCK_EMAIL:", self.execution.get_action_log(result.request_id)[0]["action_result"])

    def test_invalid_empty_malformed_sensitive_and_out_of_scope_inputs(self) -> None:
        invalid = [
            ("", "ticket", "Wi-Fi issue in the library"),
            ("Student", "ticket", ""),
            ("Student", "unknown", "Tell me a joke"),
            ("Student", "ticket", "Tell me a joke"),
            ("Student", "ticket", "Wi-Fi issue password is hunter2"),
            ("Student", "ticket", "bad\x00 input Wi-Fi issue"),
            ("Student", "email_draft", "Draft an email message to helpdesk@"),
            ("Student", "email_draft", "Tell me a joke about pizza"),
        ]
        for values in invalid:
            with self.subTest(values=values), self.assertRaises(RequestValidationError):
                self.requests.submit(*values)

    def test_generated_output_is_checked_before_return(self) -> None:
        request = validate_request("Student", "email_draft", "Draft an email message to the campus office")
        for output in (
            "Hello.\nDROP TABLE action_requests",
            "Hello.\nSELECT * FROM action_requests",
            "Run this: rm -rf C:\\data",
            "<script>alert('unsafe')</script>",
            "password hunter22",
            "This message contains profanity: shit.",
        ):
            with self.subTest(output=output):
                class UnsafeProvider:
                    name = "TEST PROVIDER"

                    def generate(self, _request):
                        return output

                with self.assertRaises(RequestValidationError):
                    DraftService(UnsafeProvider()).generate(request)

    def test_invalid_scope_text_type_fails_with_validation_error(self) -> None:
        with self.assertRaises(RequestValidationError):
            validate_request("Student", "ticket", "Campus Wi-Fi issue", scope_text=17)

    def test_edit_decision_is_not_recorded_when_proposed_text_is_invalid(self) -> None:
        request_id = self.submit_ticket()
        with self.assertRaises(RequestValidationError):
            self.approvals.edit(request_id, "Demo Reviewer", "Give me a joke")
        with opened_database(self.database_path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM approval_log WHERE request_id = ?", (request_id,)).fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
