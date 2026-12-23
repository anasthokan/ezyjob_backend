"""Request-scoped context for tracing."""

from __future__ import annotations

from contextvars import ContextVar

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
user_public_id_var: ContextVar[str | None] = ContextVar("user_public_id", default=None)


def get_request_id() -> str | None:
    return request_id_var.get()


def set_request_id(request_id: str) -> None:
    request_id_var.set(request_id)


def get_user_public_id() -> str | None:
    return user_public_id_var.get()


def set_user_public_id(user_public_id: str | None) -> None:
    user_public_id_var.set(user_public_id)


def clear_request_context() -> None:
    request_id_var.set(None)
    user_public_id_var.set(None)
