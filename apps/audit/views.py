from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.admin_api.permissions import IsPlatformAdmin
from apps.admin_api.serializers import AdminAuditLogSerializer
from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from apps.core.pagination import StandardPageNumberPagination
from apps.core.query import query_get


class AdminAuditLogListView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Audit"])
    def get(self, request):
        qs = AuditLog.objects.select_related("user").all()
        action = query_get(request, "action")
        if action:
            qs = qs.filter(action__icontains=action)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(
            AdminAuditLogSerializer(page, many=True).data,
            message="Audit logs retrieved successfully.",
        )


class AccountActivityView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Audit"])
    def get(self, request):
        qs = AuditLog.objects.filter(user=request.user)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(AuditLogSerializer(page, many=True).data)
