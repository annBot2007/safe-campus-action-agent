"""Request submission service: validate, classify, persist, and draft low-risk emails."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from .database import connect
from .drafts import DraftService
from .risk import RiskAssessment, classify_risk
from .validation import ValidatedRequest, validate_request


@dataclass(frozen=True)
class SubmissionResult:
    request_id: int
    risk: RiskAssessment
    status: str
    draft: str | None = None
    draft_mode: str | None = None
    created: bool = True


class RequestService:
    def __init__(self, database_path: str | Path, draft_service: DraftService | None = None) -> None:
        self.database_path = Path(database_path)
        self.draft_service = draft_service or DraftService()

    def submit(
        self,
        requester_name: str,
        action_type: str,
        request_details: str,
        idempotency_key: str | None = None,
        scope_text: str | None = None,
    ) -> SubmissionResult:
        request = validate_request(requester_name, action_type, request_details, scope_text=scope_text)
        risk = classify_risk(request.action_type)
        status = "pending_approval" if risk.approval_required else "pending"
        if idempotency_key is not None and (
            not isinstance(idempotency_key, str)
            or not idempotency_key.strip()
            or len(idempotency_key) > 80
        ):
            raise ValueError("Invalid submission token. Please submit the form again.")
        connection = connect(self.database_path)
        try:
            connection.execute("BEGIN IMMEDIATE")
            if idempotency_key:
                prior = connection.execute(
                    "SELECT r.request_id, r.action_type, r.request_details, r.requester_name, r.status "
                    "FROM submission_keys k JOIN action_requests r ON r.request_id = k.request_id "
                    "WHERE k.idempotency_key = ?",
                    (idempotency_key,),
                ).fetchone()
                if prior:
                    request_id = int(prior["request_id"])
                    request = ValidatedRequest(prior["requester_name"], prior["action_type"], prior["request_details"])
                    risk = classify_risk(request.action_type)
                    status = prior["status"]
                    created = False
                else:
                    prior = None
            else:
                prior = None
            if prior is None:
                created = True
                cursor = connection.execute(
                    "INSERT INTO action_requests (requester_name, action_type, request_details, status) VALUES (?, ?, ?, ?)",
                    (request.requester_name, request.action_type, request.request_details, status),
                )
                request_id = int(cursor.lastrowid)
                if idempotency_key:
                    connection.execute(
                        "INSERT INTO submission_keys (idempotency_key, request_id) VALUES (?, ?)",
                        (idempotency_key, request_id),
                    )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

        if request.action_type == "email_draft":
            draft = self.draft_service.generate(request)
            return SubmissionResult(request_id, risk, status, draft, self.draft_service.provider.name, created)
        return SubmissionResult(request_id, risk, status, created=created)
