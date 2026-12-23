from rest_framework import serializers

from apps.core.api.fields import PublicIdRelatedField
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
from apps.profiles.models import (
    Certification,
    Education,
    Experience,
    Onboarding,
    Profile,
    ProfilePreferences,
    ProfileSkill,
)


class LocationSerializer(serializers.Serializer):
    country_id = serializers.UUIDField(required=False, allow_null=True)
    region_id = serializers.UUIDField(required=False, allow_null=True)
    city = serializers.CharField(required=False, allow_blank=True, max_length=120)


class ProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", required=False)
    last_name = serializers.CharField(source="user.last_name", required=False)
    work_authorization_id = PublicIdRelatedField(
        source="work_authorization",
        queryset=WorkAuthorization.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    location = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()
    email_verified = serializers.SerializerMethodField()
    onboarding_completed = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        read_only_fields = ("public_id", "registration_completed_at")
        fields = (
            "public_id",
            "email",
            "first_name",
            "last_name",
            "preferred_name",
            "pronouns",
            "phone_country_code",
            "phone",
            "headline",
            "professional_summary",
            "linkedin_url",
            "github_url",
            "portfolio_url",
            "personal_website",
            "address_line1",
            "address_line2",
            "state",
            "postal_code",
            "country_name",
            "work_authorized",
            "needs_sponsorship_answer",
            "willing_to_relocate",
            "remote_ok",
            "over_18",
            "desired_salary",
            "notice_period",
            "how_heard",
            "gender",
            "race_ethnicity",
            "veteran_status",
            "disability_status",
            "cover_letter",
            "accepted_terms",
            "registration_completed_at",
            "job_search_status",
            "work_authorization_id",
            "recruiter_visible",
            "location",
            "avatar_url",
            "avatar_preset",
            "email_verified",
            "onboarding_completed",
        )

    def get_location(self, obj):
        return {
            "country_id": str(obj.country.public_id) if obj.country_id else None,
            "region_id": str(obj.region.public_id) if obj.region_id else None,
            "city": obj.city,
        }

    def get_avatar_url(self, obj):
        request = self.context.get("request")
        if obj.avatar:
            url = obj.avatar.url
            return request.build_absolute_uri(url) if request else url
        if obj.avatar_preset:
            return f"/static/avatars/{obj.avatar_preset}.svg"
        return None

    def get_email_verified(self, obj):
        return obj.user.email_verified_at is not None

    def get_onboarding_completed(self, obj):
        onboarding = getattr(obj.user, "onboarding", None)
        return bool(onboarding and onboarding.completed_at)

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        location = self.initial_data.get("location") or {}
        if user_data:
            for field, value in user_data.items():
                setattr(instance.user, field, value)
            instance.user.save(update_fields=list(user_data.keys()))
        if "country_id" in location:
            country_id = location.get("country_id")
            instance.country = (
                Country.objects.filter(public_id=country_id).first() if country_id else None
            )
        if "region_id" in location:
            region_id = location.get("region_id")
            instance.region = (
                Region.objects.filter(public_id=region_id).first() if region_id else None
            )
        if "city" in location:
            instance.city = location.get("city") or ""
        return super().update(instance, validated_data)


class PreferencesSerializer(serializers.ModelSerializer):
    work_model_ids = PublicIdRelatedField(
        source="work_models",
        queryset=WorkModel.objects.filter(is_active=True),
        many=True,
        required=False,
    )
    preferred_location_ids = PublicIdRelatedField(
        source="preferred_locations",
        queryset=Region.objects.filter(is_active=True),
        many=True,
        required=False,
    )
    target_experience_level_id = PublicIdRelatedField(
        source="target_experience_level",
        queryset=ExperienceLevel.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = ProfilePreferences
        fields = (
            "public_id",
            "minimum_salary",
            "target_salary",
            "currency",
            "work_model_ids",
            "preferred_location_ids",
            "target_experience_level_id",
            "needs_sponsorship",
            "weekly_application_target",
            "daily_job_alerts",
        )


class ExperienceSerializer(serializers.ModelSerializer):
    work_model_id = PublicIdRelatedField(
        source="work_model",
        queryset=WorkModel.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Experience
        fields = (
            "public_id",
            "title",
            "company_name",
            "location",
            "work_model_id",
            "start_date",
            "end_date",
            "start_label",
            "end_label",
            "is_current",
            "description",
        )


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = (
            "public_id",
            "school",
            "degree",
            "field_of_study",
            "start_date",
            "end_date",
            "graduation_year",
            "grade",
        )


class CertificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Certification
        fields = (
            "public_id",
            "name",
            "issuer",
            "credential_id",
            "issue_date",
            "expiry_date",
            "credential_url",
            "description",
        )


class ProfileSkillSerializer(serializers.ModelSerializer):
    skill_id = PublicIdRelatedField(
        source="skill", queryset=Skill.objects.filter(is_active=True)
    )
    skill_name = serializers.CharField(source="skill.name", read_only=True)

    class Meta:
        model = ProfileSkill
        fields = ("public_id", "skill_id", "skill_name", "proficiency")


class OnboardingSerializer(serializers.ModelSerializer):
    work_authorization_id = serializers.SerializerMethodField()
    country_id = serializers.SerializerMethodField()
    target_role_ids = serializers.SerializerMethodField()
    region_ids = serializers.SerializerMethodField()
    work_model_ids = serializers.SerializerMethodField()
    job_type_ids = serializers.SerializerMethodField()
    steps = serializers.SerializerMethodField()

    class Meta:
        model = Onboarding
        fields = (
            "public_id",
            "years_of_experience",
            "work_authorization_id",
            "country_id",
            "needs_sponsorship",
            "minimum_salary",
            "currency",
            "weekly_application_target",
            "target_role_ids",
            "target_role_names",
            "region_ids",
            "work_model_ids",
            "job_type_ids",
            "career_goals_completed",
            "job_preferences_completed",
            "resume_uploaded",
            "application_target_completed",
            "completed_at",
            "steps",
        )

    def get_work_authorization_id(self, obj):
        return str(obj.work_authorization.public_id) if obj.work_authorization_id else None

    def get_country_id(self, obj):
        return str(obj.country.public_id) if obj.country_id else None

    def get_target_role_ids(self, obj):
        return [str(item.public_id) for item in obj.target_roles.all()]

    def get_region_ids(self, obj):
        return [str(item.public_id) for item in obj.regions.all()]

    def get_work_model_ids(self, obj):
        return [str(item.public_id) for item in obj.work_models.all()]

    def get_job_type_ids(self, obj):
        return [str(item.public_id) for item in obj.job_types.all()]

    def get_steps(self, obj):
        return {
            "career_goals": obj.career_goals_completed,
            "job_preferences": obj.job_preferences_completed,
            "resume": obj.resume_uploaded,
            "application_target": obj.application_target_completed,
            "complete": obj.completed_at is not None,
        }


class CareerGoalsSerializer(serializers.Serializer):
    target_role_ids = PublicIdRelatedField(
        queryset=TargetRole.objects.filter(is_active=True), many=True, required=False
    )
    target_roles = serializers.ListField(
        child=serializers.CharField(max_length=120), required=False
    )
    years_of_experience = serializers.IntegerField(required=False, min_value=0)
    work_authorization_id = PublicIdRelatedField(
        queryset=WorkAuthorization.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )


class JobPreferencesOnboardingSerializer(serializers.Serializer):
    country_id = PublicIdRelatedField(
        queryset=Country.objects.filter(is_active=True), required=False, allow_null=True
    )
    region_ids = PublicIdRelatedField(
        queryset=Region.objects.filter(is_active=True), many=True, required=False
    )
    work_model_ids = PublicIdRelatedField(
        queryset=WorkModel.objects.filter(is_active=True), many=True, required=False
    )
    job_type_ids = PublicIdRelatedField(
        queryset=JobType.objects.filter(is_active=True), many=True, required=False
    )
    needs_sponsorship = serializers.BooleanField(required=False)
    minimum_salary = serializers.IntegerField(required=False, min_value=0)
    currency = serializers.CharField(required=False, max_length=3)


class ApplicationTargetSerializer(serializers.Serializer):
    weekly_application_target = serializers.IntegerField(min_value=0)


class AvatarPresetSerializer(serializers.Serializer):
    preset_id = serializers.CharField(max_length=64)
