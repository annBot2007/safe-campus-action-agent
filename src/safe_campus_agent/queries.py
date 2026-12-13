"""Read-only SQLite queries for dashboard, approval, and audit views."""

from __future__ import annotations

from pathlib import Path

from .database import connect


def dashboard_counts(database_path: str | Path) -> dict[str, int]:
    connection = connect(database_path)
    try:
        row = connection.execute(
            "SELECT "
            "(SELECT COUNT(*) FROM action_requests) AS submitted, "
            "(SELECT COUNT(*) FROM action_requests WHERE status = 'pending_approval') AS pending_approvals, "
            "(SELECT COUNT(*) FROM action_requests r WHERE r.status IN ('approved', 'completed') "
            "AND EXISTS (SELECT 1 FROM approval_log a WHERE a.request_id = r.request_id AND a.decision = 'approve')) "
            "AS approved_actions, "
            "(SELECT COUNT(*) FROM action_requests WHERE status = 'rejected') AS rejected_requests, "
            "(SELECT COUNT(*) FROM action_log WHERE action_result LIKE 'FAILED:%') AS failed_executions"
        ).fetchone()
        return {key: int(row[key]) for key in row.keys()}
    finally:
        connection.close()


def list_requests(database_path: str | Path, status: str | None = None) -> list[dict[str, object]]:
    connection = connect(database_path)
    try:
        if status:
            rows = connection.execute(
                "SELECT request_id, requester_name, action_type, request_details, status, created_at "
                "FROM action_requests WHERE status = ? ORDER BY request_id DESC",
                (status,),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT request_id, requester_name, action_type, request_details, status, created_at "
                "FROM action_requests ORDER BY request_id DESC"
            ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def get_request_lifecycle(database_path: str | Path, request_id: int) -> dict[str, object] | None:
    connection = connect(database_path)
    try:
        request = connection.execute(
            "SELECT request_id, requester_name, action_type, request_details, status, created_at "
            "FROM action_requests WHERE request_id = ?",
            (request_id,),
        ).fetchone()
        if request is None:
            return None
        approvals = connection.execute(
            "SELECT approval_id, reviewer, decision, comments, decision_time FROM approval_log "
            "WHERE request_id = ? ORDER BY approval_id",
            (request_id,),
        ).fetchall()
        actions = connection.execute(
            "SELECT action_id, action_result, executed_at FROM action_log WHERE request_id = ? ORDER BY action_id",
            (request_id,),
        ).fetchall()
        ticket = connection.execute("SELECT * FROM tickets WHERE request_id = ?", (request_id,)).fetchone()
        appointment = connection.execute("SELECT * FROM appointments WHERE request_id = ?", (request_id,)).fetchone()
        return {
            "request": dict(request),
            "approvals": [dict(row) for row in approvals],
            "actions": [dict(row) for row in actions],
            "ticket": dict(ticket) if ticket else None,
            "appointment": dict(appointment) if appointment else None,
        }
    finally:
        connection.close()
