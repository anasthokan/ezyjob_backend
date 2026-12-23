"""Read query parameters in both camelCase and snake_case."""

from __future__ import annotations

from typing import Any


def query_get(request, *names: str, default: Any = None) -> Any:
    params = request.query_params
    for name in names:
        if name in params:
            return params.get(name)
    return default


def query_bool(request, *names: str, default: bool | None = None) -> bool | None:
    raw = query_get(request, *names, default=None)
    if raw is None or raw == "":
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


def query_int(request, *names: str, default: int | None = None) -> int | None:
    raw = query_get(request, *names, default=None)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default
