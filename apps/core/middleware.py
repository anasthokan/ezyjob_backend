"""Request ID tracing and structured access logging."""

from __future__ import annotations

import logging
import re
import time
import uuid

from django.utils.deprecation import MiddlewareMixin

from apps.core.constants import MAX_REQUEST_ID_LENGTH, REQUEST_ID_HEADER
from apps.core.request_context import (
    clear_request_context,
    set_request_id,
    set_user_public_id,
)

logger = logging.getLogger("apps.core")
_SAFE_REQUEST_ID = re.compile(
    r"^[A-Za-z0-9._-]{8," + str(MAX_REQUEST_ID_LENGTH) + r"}$"
)


def _extract_request_id(request) -> str:
    incoming = request.headers.get(REQUEST_ID_HEADER, "").strip()
    if incoming and _SAFE_REQUEST_ID.match(incoming):
        return incoming
    return str(uuid.uuid4())


def _user_public_id(request) -> str | None:
    user = getattr(request, "user", None)
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    public_id = getattr(user, "public_id", None)
    return str(public_id) if public_id else None


class RequestIDMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request_id = _extract_request_id(request)
        request.request_id = request_id
        set_request_id(request_id)
        set_user_public_id(None)
        return None

    def process_response(self, request, response):
        request_id = getattr(request, "request_id", None) or _extract_request_id(
            request
        )
        response[REQUEST_ID_HEADER] = request_id
        set_user_public_id(_user_public_id(request))
        return response

    def process_exception(self, request, exception):  # noqa: ARG002
        return None


class RequestLoggingMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request._ezyjob_start = time.perf_counter()
        return None

    def process_response(self, request, response):
        duration_ms = None
        started = getattr(request, "_ezyjob_start", None)
        if started is not None:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)

        user_public_id = _user_public_id(request)
        set_user_public_id(user_public_id)

        logger.info(
            "request_completed",
            extra={
                "endpoint": request.path,
                "method": request.method,
                "status": getattr(response, "status_code", None),
                "duration_ms": duration_ms,
                "request_id": getattr(request, "request_id", None),
                "user_public_id": user_public_id,
            },
        )
        clear_request_context()
        return response
