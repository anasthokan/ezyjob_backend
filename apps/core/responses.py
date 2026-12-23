"""Standardized API envelope helpers."""

from __future__ import annotations

import math
from typing import Any
from uuid import uuid4

from rest_framework import status
from rest_framework.response import Response

from apps.core.request_context import get_request_id


def _request_id() -> str:
    return get_request_id() or str(uuid4())


def build_success_payload(
    *,
    data: Any = None,
    message: str = "Operation completed successfully.",
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "success": True,
        "message": message,
        "data": {} if data is None else data,
        "meta": meta,
        "errors": None,
        "request_id": _request_id(),
    }


def build_error_payload(
    *,
    message: str,
    errors: list[dict[str, Any]] | None = None,
    data: Any = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "success": False,
        "message": message,
        "data": data,
        "meta": meta,
        "errors": errors,
        "request_id": _request_id(),
    }


def build_pagination_meta(
    *, page: int, page_size: int, total_records: int
) -> dict[str, Any]:
    total_pages = math.ceil(total_records / page_size) if page_size else 0
    return {
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_records": total_records,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_records > 0,
        }
    }


def success_response(
    *,
    data: Any = None,
    message: str = "Operation completed successfully.",
    meta: dict[str, Any] | None = None,
    http_status: int = status.HTTP_200_OK,
) -> Response:
    return Response(
        build_success_payload(data=data, message=message, meta=meta), status=http_status
    )


def created_response(
    *,
    data: Any = None,
    message: str = "Resource created successfully.",
    meta: dict[str, Any] | None = None,
) -> Response:
    return success_response(
        data=data,
        message=message,
        meta=meta,
        http_status=status.HTTP_201_CREATED,
    )


def accepted_response(
    *,
    data: Any = None,
    message: str = "Request accepted for processing.",
) -> Response:
    return success_response(
        data=data, message=message, http_status=status.HTTP_202_ACCEPTED
    )


def paginated_response(
    *,
    data: list[Any],
    page: int,
    page_size: int,
    total_records: int,
    message: str = "Records retrieved successfully.",
) -> Response:
    return success_response(
        data=data,
        message=message,
        meta=build_pagination_meta(
            page=page, page_size=page_size, total_records=total_records
        ),
    )


def error_response(
    *,
    message: str,
    errors: list[dict[str, Any]] | None = None,
    http_status: int = status.HTTP_400_BAD_REQUEST,
    data: Any = None,
    meta: dict[str, Any] | None = None,
) -> Response:
    return Response(
        build_error_payload(message=message, errors=errors, data=data, meta=meta),
        status=http_status,
    )
