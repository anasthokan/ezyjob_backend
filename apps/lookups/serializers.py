from rest_framework import serializers

from apps.lookups.models import (
    Country,
    ExperienceLevel,
    JobType,
    Region,
    Skill,
    TargetRole,
    WorkAuthorization,
    WorkModel,
)


class LookupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = ("public_id", "code", "name", "sort_order")


class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = ("public_id", "code", "name", "iso_code", "sort_order")


class RegionSerializer(serializers.ModelSerializer):
    country_id = serializers.UUIDField(source="country.public_id", read_only=True)

    class Meta:
        model = Region
        fields = ("public_id", "code", "name", "country_id", "sort_order")


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("public_id", "code", "name", "sort_order")


class WorkModelSerializer(LookupSerializer):
    class Meta(LookupSerializer.Meta):
        model = WorkModel


class JobTypeSerializer(LookupSerializer):
    class Meta(LookupSerializer.Meta):
        model = JobType


class ExperienceLevelSerializer(LookupSerializer):
    class Meta(LookupSerializer.Meta):
        model = ExperienceLevel


class WorkAuthorizationSerializer(LookupSerializer):
    class Meta(LookupSerializer.Meta):
        model = WorkAuthorization


class TargetRoleSerializer(LookupSerializer):
    class Meta(LookupSerializer.Meta):
        model = TargetRole
