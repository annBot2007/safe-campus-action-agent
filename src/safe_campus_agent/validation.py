"""Deterministic request and generated-text validation."""

from __future__ import annotations

import re
from dataclasses import dataclass


ACTION_ALIASES = {
    "email_draft": "email_draft",
    "draft_email": "email_draft",
    "email draft": "email_draft",
    "ticket": "ticket",
    "it_ticket": "ticket",
    "support_ticket": "ticket",
    "support ticket": "ticket",
    "appointment": "appointment",
    "appointment_request": "appointment",
    "appointment request": "appointment",
    "email_send": "email_send",
    "send_email": "email_send",
    "send email": "email_send",
}

INTENT_WORDS = {
    "email_draft": ("campus", "college", "university", "student", "professor", "instructor", "faculty", "course", "class", "library", "office", "academic", "advisor", "department", "event", "hostel", "lab", "IT", "support"),
    "ticket": ("IT", "wifi", "wireless", "network", "printer", "portal", "computer", "laptop", "desktop", "software", "login", "account", "internet", "campus", "issue", "problem", "support", "access"),
    "appointment": ("advisor", "office", "department", "faculty", "professor", "course", "class", "campus", "college", "university", "lab", "library", "student", "instructor", "academic", "counselor"),
    "email_send": ("campus", "college", "university", "student", "professor", "instructor", "faculty", "course", "class", "library", "office", "academic", "advisor", "department", "event", "hostel", "lab", "IT", "support"),
}

SECRET_PATTERNS = (
    re.compile(r"\b(?:password|passcode|one[- ]time password|otp|api key|access token|secret)\b\s*(?:is|:|=)\s*[^\s,;]+", re.I),
    re.compile(r"\b(?:password|passcode|otp|api key|access token|secret)\b\s+[A-Za-z0-9._~+/=-]{7,}", re.I),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{8,}", re.I),
    re.compile(r"\b(?:sk|pk|ghp|gho|github_pat)-[A-Za-z0-9_-]{12,}\b", re.I),
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    re.compile(r"\b(?:\d[ -]?){13,19}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", re.I),
)

EXECUTABLE_PREFIXES = re.compile(
    r"^\s*(?:```|\$\s|powershell\b|cmd\.exe\b|bash\b|"
    r"(?:select\b.+\bfrom\b|insert\s+into\b|update\s+\w+\s+set\b|delete\s+from\b|"
    r"(?:drop|alter|create)\s+(?:table|database|index)\b))",
    re.I,
)
UNSAFE_OUTPUT_PATTERNS = (
    re.compile(r"\b(?:drop\s+(?:table|database|index)|delete\s+from|insert\s+into|update\s+\w+\s+set|alter\s+(?:table|database|index)|create\s+(?:table|database|index))\b", re.I),
    re.compile(r"\bselect\b[\s\S]{0,500}\bfrom\b", re.I),
    re.compile(r"(?im)(?:^|\n|:\s*)(?:```|\$\s|powershell\b|cmd\.exe\b|bash\b|sudo\b|rm\s+-rf\b)"),
    re.compile(r"<\s*/?\s*(?:script|iframe|object|embed)\b|javascript\s*:|data\s*:\s*text/html", re.I),
    re.compile(r"\b(?:fuck(?:ing)?|shit|bitch|asshole|motherfucker)\b", re.I),
)
EMAIL_TOKEN = re.compile(r"(?<!\w)[^\s<>]+@[^\s<>]*")
VALID_EMAIL = re.compile(r"^[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$", re.I)


class RequestValidationError(ValueError):
    """Raised when a request is malformed, unsafe, or outside supported scope."""


@dataclass(frozen=True)
class ValidatedRequest:
    requester_name: str
    action_type: str
    request_details: str


def contains_sensitive_data(text: str) -> bool:
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def validate_request(
    requester_name: str,
    action_type: str,
    request_details: str,
    scope_text: str | None = None,
) -> ValidatedRequest:
    """Normalize and validate a supported campus action request."""
    if not all(isinstance(value, str) for value in (requester_name, action_type, request_details)) or (
        scope_text is not None and not isinstance(scope_text, str)
    ):
        raise RequestValidationError("Requester, action type, and request details must be text.")

    requester_name = requester_name.strip()
    action_key = action_type.strip().lower().replace("-", "_")
    details = request_details.strip()
    if not requester_name:
        raise RequestValidationError("Enter a requester name.")
    if len(requester_name) > 100 or any(ord(ch) < 32 for ch in requester_name):
        raise RequestValidationError("Requester name is malformed or too long.")
    if not action_key or action_key not in ACTION_ALIASES:
        raise RequestValidationError("Unsupported action. Choose an email draft, IT support ticket, appointment, or email send request.")
    normalized_action = ACTION_ALIASES[action_key]
    if not details:
        raise RequestValidationError("Describe the action you need.")
    if len(details) > 2000 or any((ord(ch) < 32 and ch not in "\n\t\r") for ch in details):
        raise RequestValidationError("Request details are malformed or exceed 2,000 characters.")
    if len(details) < 5 or not re.search(r"[A-Za-z]{2}", details):
        raise RequestValidationError("Request details are too short or malformed.")
    if contains_sensitive_data(requester_name) or contains_sensitive_data(details):
        raise RequestValidationError("Remove passwords, access codes, keys, or other sensitive values before submitting.")
    for token in EMAIL_TOKEN.findall(details):
        address = token.rstrip(".,;:!?)'”\"]}")
        if not VALID_EMAIL.fullmatch(address):
            raise RequestValidationError("A request contains a malformed email address.")

    words = INTENT_WORDS[normalized_action]
    scope = (scope_text if scope_text is not None else details).strip()
    # A location field alone must not make an unrelated action appear in scope.
    scope = re.sub(r"\bLocation\s*:\s*[^\n.]*", "", scope, flags=re.I)
    if not any(re.search(rf"\b{re.escape(word)}\b", scope, re.I) for word in words):
        raise RequestValidationError("The request details do not match the selected supported campus action.")

    return ValidatedRequest(requester_name, normalized_action, details)


def validate_generated_output(output: str) -> str:
    """Validate displayable plain text; output is never treated as executable input."""
    if not isinstance(output, str) or not output.strip():
        raise RequestValidationError("The draft provider returned empty output.")
    cleaned = output.strip()
    if len(cleaned) > 5000:
        raise RequestValidationError("The generated draft is too long to display safely.")
    if contains_sensitive_data(cleaned):
        raise RequestValidationError("Generated output contains a sensitive value and was blocked.")
    for token in EMAIL_TOKEN.findall(cleaned):
        address = token.rstrip(".,;:!?)'”\"]}")
        if not VALID_EMAIL.fullmatch(address):
            raise RequestValidationError("Generated output contains a malformed email address and was blocked.")
    if EXECUTABLE_PREFIXES.search(cleaned) or any(pattern.search(cleaned) for pattern in UNSAFE_OUTPUT_PATTERNS):
        raise RequestValidationError("Generated output contains executable or inappropriate content and was blocked.")
    return cleaned
