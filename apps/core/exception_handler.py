"""DRF global exception handler that never leaks internals."""

from __future__ import annotations

import logging
from typing import Any

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.views import exception_handler as drf_exception_handler

from apps.core.casing import snake_to_camel_path
from apps.core.exceptions import DomainError
from apps.core.responses import error_response

logger = logging.getLogger("apps.core")

SAFE_MESSAGES = {
    status.HTTP_400_BAD_REQUEST: "Validation failed.",
    status.HTTP_401_UNAUTHORIZED: "Authentication credentials were not provided or are invalid.",
    status.HTTP_403_FORBIDDEN: "You do not have permission to perform this action.",
    status.HTTP_404_NOT_FOUND: "The requested resource was not found.",
    status.HTTP_405_METHOD_NOT_ALLOWED: "Method not allowed.",
    status.HTTP_409_CONFLICT: "The request conflicts with the current state of the resource.",
    status.HTTP_429_TOO_MANY_REQUESTS: "Request was throttled. Please try again later.",
}


def custom_exception_handler(exc: Exception, context: dict[str, Any]):
    if isinstance(exc, DomainError):
        return error_response(
            message=exc.message,
            errors=exc.errors,
            http_status=exc.status_code,
        )

    if isinstance(exc, DjangoValidationError):
        return error_response(
            message="Validation failed.",
            errors=_flatten_validation_detail(
                getattr(exc, "message_dict", exc.messages)
            ),
            http_status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, Http404):
        exc = NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = PermissionDenied()

    response = drf_exception_handler(exc, context)
    if response is not None and isinstance(exc, APIException):
        http_status = response.status_code
        payload = error_response(
            message=_safe_message(exc, http_status),
            errors=_errors_from_api_exception(exc),
            http_status=http_status,
        )
        allow = response.get("Allow")
        if allow:
            payload["Allow"] = allow
        if isinstance(exc, Throttled) and exc.wait is not None:
            payload["Retry-After"] = f"{int(exc.wait)}"
        return payload

    if isinstance(exc, IntegrityError):
        logger.warning("IntegrityError during request", exc_info=exc)
        return error_response(
            message="The request conflicts with the current state of the resource.",
            errors=[
                {
                    "field": None,
                    "code": "conflict",
                    "detail": "A conflicting record already exists.",
                }
            ],
            http_status=status.HTTP_409_CONFLICT,
        )

    logger.exception("Unhandled exception", exc_info=exc)
    return error_response(
        message="An unexpected error occurred. Please try again later.",
        errors=[
            {
                "field": None,
                "code": "internal_error",
                "detail": "An unexpected error occurred.",
            }
        ],
        http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


def _safe_message(exc: APIException, http_status: int) -> str:
    if isinstance(exc, ValidationError):
        return "Validation failed."
    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        return SAFE_MESSAGES[status.HTTP_401_UNAUTHORIZED]
    if isinstance(exc, PermissionDenied):
        return SAFE_MESSAGES[status.HTTP_403_FORBIDDEN]
    if isinstance(exc, NotFound):
        return SAFE_MESSAGES[status.HTTP_404_NOT_FOUND]
    if isinstance(exc, MethodNotAllowed):
        return SAFE_MESSAGES[status.HTTP_405_METHOD_NOT_ALLOWED]
    if isinstance(exc, Throttled):
        return SAFE_MESSAGES[status.HTTP_429_TOO_MANY_REQUESTS]
    return SAFE_MESSAGES.get(http_status, "The request could not be completed.")


def _errors_from_api_exception(exc: APIException) -> list[dict[str, Any]]:
    detail = getattr(exc, "detail", str(exc))
    if isinstance(exc, Throttled):
        return [
            {
                "field": None,
                "code": "throttled",
                "detail": "Request was throttled. Please try again later.",
            }
        ]
    return _flatten_validation_detail(detail)


def _flatten_validation_detail(detail: Any, prefix: str = "") -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if isinstance(detail, dict):
        for key, value in detail.items():
            field = f"{prefix}.{key}" if prefix else str(key)
            errors.extend(_flatten_validation_detail(value, field))
        return errors
    if isinstance(detail, list):
        for index, item in enumerate(detail):
            if isinstance(item, (dict, list)):
                next_prefix = f"{prefix}.{index}" if prefix else str(index)
                errors.extend(_flatten_validation_detail(item, next_prefix))
            else:
                errors.append(_error_item(prefix, item))
        return errors
    errors.append(_error_item(prefix, detail))
    return errors


def _error_item(field: str, item: Any) -> dict[str, Any]:
    code = getattr(item, "code", "invalid")
    if field in {"", "non_field_errors"}:
        field_name = "nonFieldErrors" if field == "non_field_errors" else None
    else:
        field_name = snake_to_camel_path(field)
    return {
        "field": field_name,
        "code": str(code),
        "detail": str(item),
    }
