"""Django HTTP error handlers that keep the public JSON contract."""

from __future__ import annotations

from uuid import uuid4

from django.http import JsonResponse

from apps.core.request_context import get_request_id


def _error_body(*, message: str, code: str) -> dict:
    return {
        "success": False,
        "message": message,
        "data": None,
        "meta": None,
        "errors": [{"field": None, "code": code, "detail": message}],
        "requestId": get_request_id() or str(uuid4()),
    }


def not_found(request, exception):  # noqa: ARG001
    return JsonResponse(
        _error_body(
            message="The requested resource was not found.",
            code="not_found",
        ),
        status=404,
    )


def server_error(request):  # noqa: ARG001
    return JsonResponse(
        _error_body(
            message="An unexpected error occurred. Please try again later.",
            code="internal_error",
        ),
        status=500,
    )
