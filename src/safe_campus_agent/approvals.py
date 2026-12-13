"""Human approval, edit, and rejection state transitions."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .database import connect
from .risk import classify_risk
from .validation import contains_sensitive_data, validate_request


class ApprovalError(ValueError):
    """Raised when a request cannot transition through the approval workflow."""


class ApprovalService:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)

    @staticmethod
    def _reviewer(reviewer: str) -> str:
        if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer.strip()) > 100:
            raise ApprovalError("Enter a reviewer name of at most 100 characters.")
        if contains_sensitive_data(reviewer):
            raise ApprovalError("Do not include passwords, keys, or other sensitive values in the reviewer field.")
        return reviewer.strip()

    def approve(
        self,
        request_id: int,
        reviewer: str,
        comments: str = "",
        expected_action_type: str | None = None,
        expected_details: str | None = None,
    ) -> None:
        self._decide(request_id, reviewer, "approve", comments, expected_action_type, expected_details)

    def reject(
        self,
        request_id: int,
        reviewer: str,
        comments: str = "",
        expected_action_type: str | None = None,
        expected_details: str | None = None,
    ) -> None:
        self._decide(request_id, reviewer, "reject", comments, expected_action_type, expected_details)

    def _decide(
        self,
        request_id: int,
        reviewer: str,
        decision: str,
        comments: str,
        expected_action_type: str | None = None,
        expected_details: str | None = None,
    ) -> None:
        reviewer = self._reviewer(reviewer)
        if not isinstance(comments, str) or len(comments) > 1000:
            raise ApprovalError("Reviewer comments must be text and no longer than 1,000 characters.")
        if contains_sensitive_data(comments):
            raise ApprovalError("Remove passwords, keys, or other sensitive values from reviewer comments.")
        connection = connect(self.database_path)
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT status, action_type, request_details FROM action_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            if row is None:
                raise ApprovalError("Request not found.")
            if row["status"] != "pending_approval":
                raise ApprovalError("Only a request awaiting approval can be approved or rejected.")
            if (
                expected_action_type is not None
                and (row["action_type"] != expected_action_type or row["request_details"] != expected_details)
            ):
                raise ApprovalError("This request changed while it was open. Reload it before recording a decision.")
            connection.execute(
                "INSERT INTO approval_log (request_id, reviewer, decision, comments) VALUES (?, ?, ?, ?)",
                (request_id, reviewer, decision, comments.strip()),
            )
            approval_id = int(connection.execute("SELECT last_insert_rowid()").fetchone()[0])
            if decision == "approve":
                connection.execute(
                    "INSERT INTO approval_snapshots (approval_id, request_id, action_type, request_details) "
                    "VALUES (?, ?, ?, ?)",
                    (approval_id, request_id, row["action_type"], row["request_details"]),
                )
            new_status = "approved" if decision == "approve" else "rejected"
            connection.execute("UPDATE action_requests SET status = ? WHERE request_id = ?", (new_status, request_id))
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def edit(
        self,
        request_id: int,
        reviewer: str,
        new_details: str,
        comments: str = "",
        new_action_type: str | None = None,
        expected_action_type: str | None = None,
        expected_details: str | None = None,
    ) -> None:
        reviewer = self._reviewer(reviewer)
        if not isinstance(comments, str) or len(comments) > 1000:
            raise ApprovalError("Reviewer comments must be text and no longer than 1,000 characters.")
        if contains_sensitive_data(comments):
            raise ApprovalError("Remove passwords, keys, or other sensitive values from reviewer comments.")
        connection = connect(self.database_path)
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT requester_name, action_type, request_details, status FROM action_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            if row is None:
                raise ApprovalError("Request not found.")
            if row["status"] not in ("pending_approval", "approved"):
                raise ApprovalError("Only pending or approved, unexecuted requests can be edited.")
            if (
                expected_action_type is not None
                and (row["action_type"] != expected_action_type or row["request_details"] != expected_details)
            ):
                raise ApprovalError("This request changed while it was open. Reload it before editing.")
            proposed_type = row["action_type"] if new_action_type is None else new_action_type
            validated = validate_request(row["requester_name"], proposed_type, new_details)
            changed = (
                validated.action_type != row["action_type"]
                or validated.request_details != row["request_details"]
            )
            connection.execute(
                "INSERT INTO approval_log (request_id, reviewer, decision, comments) VALUES (?, ?, 'edit', ?)",
                (request_id, reviewer, comments.strip()),
            )
            if changed:
                risk = classify_risk(validated.action_type)
                status = "pending_approval" if risk.approval_required else "pending"
                connection.execute(
                    "UPDATE action_requests SET action_type = ?, request_details = ?, status = ? WHERE request_id = ?",
                    (validated.action_type, validated.request_details, status, request_id),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
