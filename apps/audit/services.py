from __future__ import annotations

from typing import Any

from apps.audit.models import AuditLog


def log_event(
    *,
    user=None,
    action: str,
    resource_type: str = "",
    resource_id: str = "",
    ip: str | None = None,
    user_agent: str = "",
    meta: dict[str, Any] | None = None,
    request=None,
) -> AuditLog:
    if request is not None:
        from apps.core.http_utils import get_client_ip

        ip = ip or get_client_ip(request)
        user_agent = user_agent or request.META.get("HTTP_USER_AGENT", "")
        if user is None and getattr(request, "user", None) and request.user.is_authenticated:
            user = request.user
    return AuditLog.objects.create(
        user=user,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id else "",
        ip=ip,
        user_agent=user_agent or "",
        meta=meta or {},
    )
