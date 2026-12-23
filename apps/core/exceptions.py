"""Domain exceptions that map onto the standard API error envelope."""

from __future__ import annotations

from typing import Any


class DomainError(Exception):
    status_code = 400
    default_code = "domain_error"
    default_message = "A business rule was violated."

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        field: str | None = None,
        errors: list[dict[str, Any]] | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.code = code or self.default_code
        self.field = field
        self.errors = errors or [
            {"field": field, "code": self.code, "detail": self.message}
        ]
        super().__init__(self.message)


class ConflictError(DomainError):
    status_code = 409
    default_code = "conflict"
    default_message = "The request conflicts with the current state of the resource."


class NotFoundError(DomainError):
    status_code = 404
    default_code = "not_found"
    default_message = "The requested resource was not found."
