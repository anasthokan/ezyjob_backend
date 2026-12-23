from django.utils.text import slugify
from rest_framework import serializers

from apps.sources.models import JobSource, SourceStatus


def normalize_source_code(value: str) -> str:
    slug = slugify(value)[:64]
    if not slug:
        raise serializers.ValidationError(
            "Use letters and numbers for the source code."
        )
    return slug


def unique_source_code(name: str) -> str:
    base = slugify(name)[:60] or "source"
    candidate = base
    suffix = 2
    while JobSource.objects.filter(code=candidate).exists():
        tail = f"-{suffix}"
        candidate = f"{base[: 64 - len(tail)]}{tail}"
        suffix += 1
    return candidate


class JobSourceSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    code = serializers.CharField(required=False, allow_blank=True, max_length=64)
    integration_type_label = serializers.CharField(
        source="get_integration_type_display", read_only=True
    )
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    health_status_label = serializers.CharField(
        source="get_health_status_display", read_only=True
    )
    is_active = serializers.BooleanField(read_only=True)
    detail = serializers.CharField(source="host_label", read_only=True)
    type = serializers.CharField(source="get_integration_type_display", read_only=True)
    type_class = serializers.SerializerMethodField()
    status_class = serializers.SerializerMethodField()
    volume = serializers.SerializerMethodField()
    dup = serializers.SerializerMethodField()
    dup_tone = serializers.SerializerMethodField()
    synced = serializers.SerializerMethodField()
    action = serializers.SerializerMethodField()

    class Meta:
        model = JobSource
        fields = (
            "id",
            "public_id",
            "name",
            "code",
            "host_label",
            "detail",
            "integration_type",
            "integration_type_label",
            "type",
            "type_class",
            "status",
            "status_label",
            "status_class",
            "is_active",
            "health_status",
            "health_status_label",
            "endpoint_url",
            "notes",
            "jobs_ingested_per_day",
            "duplicate_rate",
            "volume",
            "dup",
            "dup_tone",
            "last_synced_at",
            "synced",
            "action",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "public_id",
            "detail",
            "type",
            "type_class",
            "status_class",
            "jobs_ingested_per_day",
            "duplicate_rate",
            "volume",
            "dup",
            "dup_tone",
            "last_synced_at",
            "synced",
            "action",
            "created_at",
            "updated_at",
        )

    def get_type_class(self, obj) -> str:
        mapping = {
            "native_api": "pro",
            "multi_node": "enterprise",
            "rss_web_clip": "pro",
        }
        return mapping.get(obj.integration_type, "")

    def get_status_class(self, obj) -> str:
        if obj.health_status == "degrading":
            return "pending"
        return "active" if obj.status == SourceStatus.ACTIVE else "paused"

    def get_volume(self, obj) -> str:
        return f"{obj.jobs_ingested_per_day:,} jobs"

    def get_dup(self, obj) -> str:
        return f"{obj.duplicate_rate}%"

    def get_dup_tone(self, obj) -> str:
        rate = float(obj.duplicate_rate or 0)
        return "#b45309" if rate >= 2 else "#047857"

    def get_synced(self, obj) -> str:
        if not obj.last_synced_at:
            return "Never"
        from django.utils import timezone
        from django.utils.timesince import timesince

        return f"{timesince(obj.last_synced_at, timezone.now())} ago"

    def get_action(self, obj) -> str:
        if obj.health_status == "degrading":
            return "Restart Node"
        return "Force Sync"

    def validate_code(self, value: str) -> str:
        if not value:
            return ""
        return normalize_source_code(value)

    def validate(self, attrs):
        raw_code = attrs.get("code", None)
        if raw_code == "":
            attrs.pop("code", None)
            raw_code = None
        if raw_code:
            qs = JobSource.objects.filter(code=raw_code)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"code": "A source with this code already exists."}
                )
        elif self.instance is None:
            attrs["code"] = unique_source_code(attrs.get("name", ""))
        return attrs


class JobSourceStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=SourceStatus.choices)

    def validate_status(self, value: str) -> str:
        return value.strip().lower()
