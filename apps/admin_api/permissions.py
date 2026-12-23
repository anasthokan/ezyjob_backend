from rest_framework.permissions import BasePermission

from apps.accounts.models import UserRole


class IsPlatformAdmin(BasePermission):
    """Allow Django staff or users with role=ADMIN."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if not user.is_active:
            return False
        return bool(user.is_staff or getattr(user, "role", None) == UserRole.ADMIN)
