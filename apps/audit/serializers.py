from rest_framework import serializers

from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = (
            "public_id",
            "action",
            "resource_type",
            "resource_id",
            "ip",
            "user_agent",
            "meta",
            "created_at",
        )
        read_only_fields = fields
