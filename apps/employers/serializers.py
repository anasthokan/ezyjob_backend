from rest_framework import serializers

from apps.core.api.fields import PublicIdRelatedField
from apps.documents.models import Document
from apps.employers.models import (
    ApplicantStatus,
    CompanyProfile,
    EmployerJobStatus,
    EmployerProfile,
    JobApplicant,
)
from apps.jobs.models import Job
from apps.jobs.portal import create_portal_job
from apps.lookups.models import Country, Region


class EmployerProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", required=False)
    last_name = serializers.CharField(source="user.last_name", required=False)

    class Meta:
        model = EmployerProfile
        fields = (
            "public_id",
            "email",
            "first_name",
            "last_name",
            "phone",
            "title",
            "linkedin_url",
        )

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        user = instance.user
        user_fields = []
        for key in ("first_name", "last_name"):
            if key in user_data:
                setattr(user, key, user_data[key])
                user_fields.append(key)
        if user_fields:
            user.save(update_fields=user_fields)
        return super().update(instance, validated_data)


class CompanyProfileSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
    verification = serializers.CharField(source="verification_status", read_only=True)
    status = serializers.CharField(source="account_status", read_only=True)

    class Meta:
        model = CompanyProfile
        fields = (
            "public_id",
            "name",
            "domain",
            "website",
            "industry",
            "company_size",
            "location",
            "description",
            "logo_url",
            "contact_email",
            "contact_phone",
            "linkedin_url",
            "accepted_work_authorizations",
            "accepted_terms",
            "verification",
            "verification_status",
            "status",
            "account_status",
            "tier",
            "founded_year",
            "ats_name",
            "seats",
        )
        read_only_fields = (
            "verification",
            "verification_status",
            "status",
            "account_status",
        )

    def get_logo_url(self, obj):
        request = self.context.get("request")
        if obj.logo:
            url = obj.logo.url
            return request.build_absolute_uri(url) if request else url
        return None


class EmployerJobPostSerializer(serializers.ModelSerializer):
    company_id = serializers.UUIDField(source="employer_company.public_id", read_only=True)
    country_id = PublicIdRelatedField(
        source="country",
        queryset=Country.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    region_id = PublicIdRelatedField(
        source="region",
        queryset=Region.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    applicant_count = serializers.SerializerMethodField()
    is_published = serializers.SerializerMethodField()
    id = serializers.UUIDField(source="public_id", read_only=True)
    e_verify = serializers.BooleanField(required=False, default=False)
    application_url = serializers.URLField(
        source="url", required=False, allow_blank=True, max_length=1000
    )

    class Meta:
        model = Job
        fields = (
            "id",
            "public_id",
            "company_id",
            "title",
            "description",
            "location",
            "country_id",
            "region_id",
            "work_mode",
            "employment_type",
            "experience_level",
            "salary_min",
            "salary_max",
            "currency",
            "h1b_available",
            "e_verify",
            "requires_clearance",
            "status",
            "department",
            "skills",
            "rejection_reason",
            "application_url",
            "applicant_count",
            "is_published",
            "posted_at",
            "closed_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "public_id",
            "company_id",
            "rejection_reason",
            "applicant_count",
            "is_published",
            "posted_at",
            "closed_at",
            "created_at",
            "updated_at",
            "status",
        )

    def get_applicant_count(self, obj) -> int:
        return obj.applicants.count()

    def get_is_published(self, obj) -> bool:
        return obj.status == EmployerJobStatus.ACTIVE

    def create(self, validated_data):
        e_verify = validated_data.pop("e_verify", False)
        posted_by = validated_data.pop("posted_by")
        employer_company = validated_data.pop("employer_company")
        # Always draft on create — live only after admin approve.
        validated_data.pop("status", None)
        return create_portal_job(
            posted_by=posted_by,
            employer_company=employer_company,
            e_verify=e_verify,
            status=EmployerJobStatus.DRAFT,
            **validated_data,
        )

    def update(self, instance, validated_data):
        e_verify = validated_data.pop("e_verify", None)
        validated_data.pop("status", None)
        validated_data.pop("is_active", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        if e_verify is not None:
            instance.e_verify = e_verify
        if instance.employer_company_id and not instance.company:
            instance.company = instance.employer_company.name
        # Never let employer edits flip a portal job live.
        if instance.status != EmployerJobStatus.ACTIVE:
            instance.is_active = False
        instance.save()
        return instance


class JobApplicantSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    job_id = serializers.UUIDField(source="job.public_id", read_only=True)
    candidate_id = serializers.UUIDField(source="candidate.public_id", read_only=True)
    candidate_email = serializers.EmailField(source="candidate.email", read_only=True)
    candidate_first_name = serializers.CharField(source="candidate.first_name", read_only=True)
    candidate_last_name = serializers.CharField(source="candidate.last_name", read_only=True)
    name = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    job_title = serializers.SerializerMethodField()
    match_score = serializers.IntegerField(source="ats_score", read_only=True, allow_null=True)
    score = serializers.IntegerField(source="ats_score", read_only=True, allow_null=True)
    resume_id = PublicIdRelatedField(
        source="resume",
        queryset=Document.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = JobApplicant
        fields = (
            "id",
            "public_id",
            "job_id",
            "candidate_id",
            "candidate_email",
            "candidate_first_name",
            "candidate_last_name",
            "name",
            "full_name",
            "role",
            "job_title",
            "resume_id",
            "cover_letter",
            "status",
            "ats_score",
            "match_score",
            "score",
            "notes",
            "shortlisted",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "public_id",
            "job_id",
            "candidate_id",
            "candidate_email",
            "candidate_first_name",
            "candidate_last_name",
            "name",
            "full_name",
            "role",
            "job_title",
            "match_score",
            "score",
            "created_at",
            "updated_at",
        )

    def get_name(self, obj) -> str:
        full = f"{obj.candidate.first_name} {obj.candidate.last_name}".strip()
        return full or obj.candidate.email

    def get_full_name(self, obj) -> str:
        return self.get_name(obj)

    def get_role(self, obj) -> str:
        profile = getattr(obj.candidate, "profile", None)
        return (profile.headline if profile else "") or obj.job.title

    def get_job_title(self, obj) -> str:
        return obj.job.title


class ApplicantStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ApplicantStatus.choices)


class ApplicantShortlistSerializer(serializers.Serializer):
    shortlisted = serializers.BooleanField()


class EmployerJobStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=EmployerJobStatus.choices, required=False)


class EmployerTalentSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    verified = serializers.BooleanField()
    experience = serializers.CharField()
    role = serializers.CharField()
    score = serializers.IntegerField()
    score_label = serializers.CharField()
    visa = serializers.CharField()
    visa_key = serializers.CharField()
    status = serializers.CharField()
    avatar_bg = serializers.CharField()
    skills = serializers.ListField(child=serializers.CharField())
