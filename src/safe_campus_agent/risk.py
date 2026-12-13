"""Explainable, deterministic action risk classification."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RiskAssessment:
    level: str
    rationale: str
    approval_required: bool


def classify_risk(action_type: str) -> RiskAssessment:
    action = action_type.strip().lower()
    if action == "email_draft":
        return RiskAssessment("Low", "Preparing an email draft does not send it or create an official record.", False)
    if action == "ticket":
        return RiskAssessment("High", "Creating an IT ticket creates an official support record and requires human approval.", True)
    if action == "appointment":
        return RiskAssessment("High", "Creating an appointment request affects another person or an official schedule and requires human approval.", True)
    if action == "email_send":
        return RiskAssessment("High", "Sending an email communicates externally and requires human approval.", True)
    raise ValueError(f"Unsupported action type for risk classification: {action_type}")
