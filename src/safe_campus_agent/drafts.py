"""Mock-first draft generation behind a small provider interface."""

from __future__ import annotations

from typing import Protocol

from .validation import ValidatedRequest, validate_generated_output


class DraftProvider(Protocol):
    """A provider returns text only; it has no execution or database capability."""

    name: str

    def generate(self, request: ValidatedRequest) -> str: ...


class MockDraftProvider:
    """Credential-free deterministic provider for demos and tests."""

    name = "MOCK DRAFT MODE"

    def generate(self, request: ValidatedRequest) -> str:
        return (
            "Subject: Request for assistance\n\n"
            f"Hello,\n\nI am writing regarding the following request: {request.request_details}\n\n"
            "Could you please let me know the appropriate next steps?\n\n"
            "Thank you.\n"
            f"{request.requester_name}"
        )


class DraftService:
    def __init__(self, provider: DraftProvider | None = None) -> None:
        self.provider = provider or MockDraftProvider()

    def generate(self, request: ValidatedRequest) -> str:
        """Return validated plain text; no generated content is executed."""
        return validate_generated_output(self.provider.generate(request))
