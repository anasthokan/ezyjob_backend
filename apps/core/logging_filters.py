"""Structured logging helpers. Never log secrets or document bodies."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

from apps.core.request_context import get_request_id, get_user_public_id

_REDACTED_KEYS = {
    "password",
    "password1",
    "password2",
    "old_password",
    "new_password",
    "token",
    "access",
    "refresh",
    "authorization",
    "secret",
    "client_secret",
    "api_key",
}


class RequestContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = (
            getattr(record, "request_id", None) or get_request_id() or "-"
        )
        record.user_public_id = (
            getattr(record, "user_public_id", None) or get_user_public_id() or "-"
        )
        record.endpoint = getattr(record, "endpoint", "-")
        record.method = getattr(record, "method", "-")
        record.status = getattr(record, "status", "-")
        record.duration_ms = getattr(record, "duration_ms", "-")
        return True


class StructuredJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
            "user_public_id": getattr(record, "user_public_id", "-"),
            "endpoint": getattr(record, "endpoint", "-"),
            "method": getattr(record, "method", "-"),
            "status": getattr(record, "status", "-"),
            "duration_ms": getattr(record, "duration_ms", "-"),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def redact_mapping(data: dict) -> dict:
    redacted = {}
    for key, value in data.items():
        if str(key).lower() in _REDACTED_KEYS:
            redacted[key] = "[REDACTED]"
        elif isinstance(value, dict):
            redacted[key] = redact_mapping(value)
        else:
            redacted[key] = value
    return redacted
