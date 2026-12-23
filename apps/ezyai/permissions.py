from rest_framework.permissions import BasePermission

from apps.accounts.models import UserRole


class IsCandidate(BasePermission):
    """Allow authenticated candidate accounts only."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and getattr(user, "role", None) == UserRole.CANDIDATE
        )
