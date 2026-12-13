"""Backend execution gate and local, auditable action adapters."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .database import connect


@dataclass(frozen=True)
class ExecutionResult:
    success: bool
    message: str
    action_id: int | None = None
    record_id: int | None = None
    record_reference: str | None = None


class RequestNotFoundError(LookupError):
    """A request ID does not exist, so no related audit row can be stored."""


class ExecutionService:
    """Execute approved local actions; no generated text is interpreted as code or SQL."""

    def __init__(
        self,
        database_path: str | Path,
        before_execute: Callable[[str], None] | None = None,
    ) -> None:
        self.database_path = Path(database_path)
        self.before_execute = before_execute

    def execute(self, request_id: int) -> ExecutionResult:
        connection = connect(self.database_path)
        try:
            connection.execute("BEGIN IMMEDIATE")
            request = connection.execute(
                "SELECT request_id, requester_name, action_type, request_details, status "
                "FROM action_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            if request is None:
                raise RequestNotFoundError(f"Request {request_id} was not found.")

            prior = connection.execute(
                "SELECT action_id FROM action_log WHERE request_id = ? "
                "AND (action_result LIKE 'SUCCESS:%' OR action_result LIKE 'FAILED:%' OR action_result LIKE 'MOCK_EMAIL:%') LIMIT 1",
                (request_id,),
            ).fetchone()
            if prior:
                return self._log_block(connection, request_id, "Duplicate execution prevented; this request already had an execution attempt.")

            high_risk_types = {"ticket", "appointment", "email_send"}
            if request["action_type"] in high_risk_types and request["status"] != "approved":
                return self._log_block(connection, request_id, f"Execution blocked: request status is {request['status']}; human approval is required.")
            if request["action_type"] in high_risk_types:
                latest_decision = connection.execute(
                    "SELECT decision FROM approval_log WHERE request_id = ? ORDER BY approval_id DESC LIMIT 1",
                    (request_id,),
                ).fetchone()
                if latest_decision is None or latest_decision["decision"] not in ("approve", "edit"):
                    status = "rejected" if latest_decision and latest_decision["decision"] == "reject" else "pending_approval"
                    connection.execute("UPDATE action_requests SET status = ? WHERE request_id = ?", (status, request_id))
                    return self._log_block(connection, request_id, "Execution blocked: the latest reviewer decision does not authorize this action.")
                approval = connection.execute(
                    "SELECT a.decision, s.action_type, s.request_details "
                    "FROM approval_log a LEFT JOIN approval_snapshots s ON s.approval_id = a.approval_id "
                    "WHERE a.request_id = ? AND a.decision = 'approve' "
                    "ORDER BY a.approval_id DESC LIMIT 1",
                    (request_id,),
                ).fetchone()
                if approval is None or approval["decision"] != "approve" or approval["action_type"] is None:
                    connection.execute(
                        "UPDATE action_requests SET status = 'pending_approval' WHERE request_id = ?",
                        (request_id,),
                    )
                    return self._log_block(connection, request_id, "Execution blocked: no current approval snapshot exists. Fresh approval is required.")
                if (
                    approval["action_type"] != request["action_type"]
                    or approval["request_details"] != request["request_details"]
                ):
                    connection.execute(
                        "UPDATE action_requests SET status = 'pending_approval' WHERE request_id = ?",
                        (request_id,),
                    )
                    return self._log_block(connection, request_id, "Execution blocked: the approved action changed. Fresh approval is required.")
            if request["action_type"] == "email_draft":
                return self._log_block(connection, request_id, "Execution blocked: an email draft is text only and is not an external action.")
            if request["action_type"] not in high_risk_types:
                return self._log_block(connection, request_id, "Execution blocked: unsupported action type.")

            connection.execute("SAVEPOINT action_effect")
            try:
                if self.before_execute is not None:
                    self.before_execute(request["action_type"])
                if request["action_type"] == "ticket":
                    ticket_ref = f"SC-TKT-{request_id:06d}"
                    cursor = connection.execute(
                        "INSERT INTO tickets (request_id, ticket_reference, requester_name, issue_details) VALUES (?, ?, ?, ?)",
                        (request_id, ticket_ref, request["requester_name"], request["request_details"]),
                    )
                    record_id = int(cursor.lastrowid)
                    message = f"SUCCESS: simulated local IT ticket {ticket_ref} was stored in SQLite."
                    result = ExecutionResult(True, message, record_reference=ticket_ref, record_id=record_id)
                elif request["action_type"] == "appointment":
                    cursor = connection.execute(
                        "INSERT INTO appointments (request_id, requester_name, appointment_details) VALUES (?, ?, ?)",
                        (request_id, request["requester_name"], request["request_details"]),
                    )
                    record_id = int(cursor.lastrowid)
                    message = f"SUCCESS: simulated appointment request {record_id} was stored in SQLite after approval."
                    result = ExecutionResult(True, message, record_reference=f"SC-APT-{record_id:06d}", record_id=record_id)
                else:
                    # This adapter is deliberately local and makes no network call.
                    message = "MOCK_EMAIL: no email was sent; the approved send request was recorded as a mock-only outcome."
                    result = ExecutionResult(True, message)
                connection.execute("UPDATE action_requests SET status = 'completed' WHERE request_id = ?", (request_id,))
                cursor = connection.execute(
                    "INSERT INTO action_log (request_id, action_result) VALUES (?, ?)", (request_id, message)
                )
                result = ExecutionResult(
                    result.success,
                    result.message,
                    action_id=int(cursor.lastrowid),
                    record_id=result.record_id,
                    record_reference=result.record_reference,
                )
                connection.execute("RELEASE SAVEPOINT action_effect")
                connection.commit()
                return result
            except Exception as exc:
                try:
                    connection.execute("ROLLBACK TO SAVEPOINT action_effect")
                    connection.execute("RELEASE SAVEPOINT action_effect")
                except sqlite3.Error:
                    # If SQLite cannot roll back the action savepoint, do not claim or audit success.
                    connection.rollback()
                    raise
                message = f"FAILED: local or simulated action failed ({type(exc).__name__}). No success is claimed."
                connection.execute("UPDATE action_requests SET status = 'failed' WHERE request_id = ?", (request_id,))
                cursor = connection.execute(
                    "INSERT INTO action_log (request_id, action_result) VALUES (?, ?)", (request_id, message)
                )
                connection.commit()
                return ExecutionResult(False, message, action_id=int(cursor.lastrowid))
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _log_block(connection: sqlite3.Connection, request_id: int, message: str) -> ExecutionResult:
        text = f"BLOCKED: {message}"
        cursor = connection.execute(
            "INSERT INTO action_log (request_id, action_result) VALUES (?, ?)", (request_id, text)
        )
        connection.commit()
        return ExecutionResult(False, text, action_id=int(cursor.lastrowid))

    def get_ticket(self, request_id: int) -> dict[str, object] | None:
        return self._get_record("tickets", request_id)

    def get_appointment(self, request_id: int) -> dict[str, object] | None:
        return self._get_record("appointments", request_id)

    def get_action_log(self, request_id: int) -> list[dict[str, object]]:
        connection = connect(self.database_path)
        try:
            rows = connection.execute(
                "SELECT action_id, request_id, action_result, executed_at FROM action_log WHERE request_id = ? ORDER BY action_id",
                (request_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def _get_record(self, table: str, request_id: int) -> dict[str, object] | None:
        # Table names are selected internally; caller input is only a bound value.
        connection = connect(self.database_path)
        try:
            row = connection.execute(f"SELECT * FROM {table} WHERE request_id = ?", (request_id,)).fetchone()
            return dict(row) if row else None
        finally:
            connection.close()
