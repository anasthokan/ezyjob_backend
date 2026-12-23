from rest_framework import serializers

from apps.jobs.models import Company, Job, SavedSearch


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = (
            "public_id",
            "name",
            "website",
            "h1b_sponsor",
            "sponsorship_notes",
            "logo_url",
        )


class JobSerializer(serializers.ModelSerializer):
    company_ref = CompanySerializer(read_only=True)
    bookmarked = serializers.SerializerMethodField()
    source_url = serializers.CharField(source="url", read_only=True)
    application_url = serializers.CharField(source="url", read_only=True)
    source_code = serializers.CharField(source="platform", read_only=True)
    external_job_id = serializers.CharField(source="source_id", read_only=True)

    class Meta:
        model = Job
        fields = (
            "public_id",
            "source_id",
            "title",
            "company",
            "company_ref",
            "skills",
            "state",
            "location",
            "platform",
            "days_ago",
            "url",
            "posted_at",
            "first_seen_at",
            "last_seen_at",
            "e_verified",
            "e_verify_name",
            "description",
            "raw_description",
            "is_active",
            "source_url",
            "application_url",
            "source_code",
            "external_job_id",
            "bookmarked",
        )

    def get_bookmarked(self, obj):
        ids = self.context.get("bookmarked_ids")
        if ids is None:
            return False
        return obj.id in ids


class SavedSearchSerializer(serializers.ModelSerializer):
    platforms = serializers.ListField(child=serializers.CharField(), required=False, write_only=True)
    states = serializers.ListField(child=serializers.CharField(), required=False, write_only=True)
    e_verified = serializers.CharField(required=False, write_only=True)
    skills = serializers.ListField(child=serializers.CharField(), required=False, write_only=True)

    class Meta:
        model = SavedSearch
        fields = (
            "public_id",
            "name",
            "keywords",
            "filters",
            "alerts_enabled",
            "alert_frequency",
            "created_at",
            "updated_at",
            "platforms",
            "states",
            "e_verified",
            "skills",
        )
        read_only_fields = ("filters", "created_at", "updated_at", "public_id")

    def _filters_from(self, validated):
        keys = ("platforms", "states", "e_verified", "skills")
        payload = {}
        for key in keys:
            if key in validated:
                value = validated.pop(key)
                payload[key] = value
        return payload, validated

    def create(self, validated_data):
        extra, data = self._filters_from(validated_data)
        data["filters"] = extra
        return super().create(data)

    def update(self, instance, validated_data):
        extra, data = self._filters_from(validated_data)
        if extra:
            filters = dict(instance.filters or {})
            filters.update(extra)
            data["filters"] = filters
        return super().update(instance, data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.update(instance.filters or {})
        return data


class SavedSearchAlertSerializer(serializers.Serializer):
    alerts_enabled = serializers.BooleanField(required=False)
    alert_frequency = serializers.CharField(required=False)


class ApplyFromJobSerializer(serializers.Serializer):
    resume_id = serializers.UUIDField(required=False, allow_null=True)
    cover_letter_id = serializers.UUIDField(required=False, allow_null=True)
