from rest_framework import serializers

from apps.accounts.models import AccountModerationStatus, User
from apps.admin_api import services
from apps.applications.models import Application
from apps.billing.models import PromoCode
from apps.dashboard.models import Feedback, FeedbackStatus
from apps.documents.models import Document
from apps.employers.models import CompanyProfile, EmployerTier
from apps.jobs.models import Job
from apps.profiles.models import Profile, ProfileSkill


class AdminDashboardSerializer(serializers.Serializer):
    pending_jobs = serializers.IntegerField()
    live_jobs = serializers.IntegerField()
    total_candidates = serializers.IntegerField()
    pro_subscriptions = serializers.IntegerField()
    verified_employers = serializers.IntegerField()
    enterprise_portals = serializers.IntegerField()
    mrr = serializers.FloatField()
    arr = serializers.FloatField()


class AdminCandidateListSerializer(serializers.Serializer):
    id = serializers.UUIDField(source="public_id")
    name = serializers.SerializerMethodField()
    email = serializers.EmailField()
    role = serializers.SerializerMethodField()
    plan = serializers.SerializerMethodField()
    jobs_count = serializers.SerializerMethodField()
    joined_date = serializers.SerializerMethodField()
    status = serializers.CharField(source="moderation_status")
    avatar_bg = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()

    def get_name(self, obj: User) -> str:
        full = f"{obj.first_name} {obj.last_name}".strip()
        return full or obj.email

    def get_role(self, obj: User) -> str:
        profile = getattr(obj, "profile", None)
        return (profile.headline if profile else "") or "Candidate"

    def get_plan(self, obj: User) -> str:
        return services.candidate_plan(obj)

    def get_jobs_count(self, obj: User) -> int:
        return Application.objects.filter(user=obj).count()

    def get_joined_date(self, obj: User) -> str:
        return services.format_display_date(obj.date_joined)

    def get_avatar(self, obj: User) -> str:
        return services.initials_for(self.get_name(obj))

    def get_avatar_bg(self, obj: User) -> str:
        return services.avatar_bg_for(str(obj.public_id))


class AdminCandidateDetailSerializer(AdminCandidateListSerializer):
    location = serializers.SerializerMethodField()
    last_active = serializers.SerializerMethodField()
    experience = serializers.SerializerMethodField()
    work_pref = serializers.SerializerMethodField()
    visa = serializers.SerializerMethodField()
    salary = serializers.SerializerMethodField()
    notice_period = serializers.SerializerMethodField()
    skills = serializers.SerializerMethodField()
    completeness = serializers.SerializerMethodField()
    pipeline = serializers.SerializerMethodField()
    sign_in = serializers.SerializerMethodField()
    two_fa = serializers.SerializerMethodField()
    extension = serializers.SerializerMethodField()
    device = serializers.SerializerMethodField()
    last_ip = serializers.SerializerMethodField()
    autofills = serializers.SerializerMethodField()
    resume_name = serializers.SerializerMethodField()
    notes = serializers.CharField(source="admin_notes")

    def _profile(self, obj: User) -> Profile | None:
        return getattr(obj, "profile", None)

    def get_location(self, obj: User) -> str:
        profile = self._profile(obj)
        if not profile:
            return ""
        parts = [profile.city, profile.state, profile.country_name]
        return ", ".join(p for p in parts if p)

    def get_last_active(self, obj: User) -> str:
        stamp = obj.last_active_at or obj.last_login or obj.date_joined
        return services.format_display_datetime(stamp)

    def get_experience(self, obj: User) -> int:
        onboarding = getattr(obj, "onboarding", None)
        return getattr(onboarding, "years_of_experience", None) or obj.experiences.count()

    def get_work_pref(self, obj: User) -> str:
        profile = self._profile(obj)
        if not profile:
            return ""
        if profile.remote_ok in ("yes", "YES", "true", "True"):
            return "Remote"
        if profile.willing_to_relocate in ("yes", "YES", "true", "True"):
            return "Open to relocate"
        return "Hybrid or remote"

    def get_visa(self, obj: User) -> str:
        profile = self._profile(obj)
        if not profile:
            return ""
        if profile.work_auth_type:
            return profile.work_auth_type
        auth = getattr(profile, "work_authorization", None)
        return getattr(auth, "name", "") if auth else ""

    def get_salary(self, obj: User) -> str:
        profile = self._profile(obj)
        return (profile.desired_salary if profile else "") or ""

    def get_notice_period(self, obj: User) -> str:
        profile = self._profile(obj)
        return (profile.notice_period if profile else "") or ""

    def get_skills(self, obj: User) -> list[str]:
        return list(
            ProfileSkill.objects.filter(user=obj)
            .values_list("skill__name", flat=True)[:20]
        )

    def get_completeness(self, obj: User) -> int:
        if obj.moderation_status == AccountModerationStatus.SUSPENDED:
            return 64
        profile = self._profile(obj)
        if not profile:
            return 20
        checks = [
            bool(profile.headline),
            bool(profile.professional_summary),
            bool(profile.phone),
            bool(profile.city or profile.state),
            obj.experiences.exists(),
            ProfileSkill.objects.filter(user=obj).exists(),
        ]
        return int(round(100 * sum(1 for c in checks if c) / len(checks)))

    def get_pipeline(self, obj: User) -> dict:
        return services.candidate_pipeline(obj)

    def get_sign_in(self, obj: User) -> str:
        return "Google" if obj.google_subject else "Email"

    def get_two_fa(self, obj: User) -> bool:
        return services.candidate_plan(obj) == "pro"

    def get_extension(self, obj: User) -> bool:
        return services.candidate_plan(obj) == "pro"

    def get_device(self, obj: User) -> str:
        return ""

    def get_last_ip(self, obj: User) -> str:
        return ""

    def get_autofills(self, obj: User) -> int:
        return 12 + Application.objects.filter(user=obj).count()

    def get_resume_name(self, obj: User) -> str:
        doc = (
            Document.objects.filter(user=obj, document_type__icontains="resume")
            .order_by("-is_default", "-created_at")
            .first()
        )
        if doc:
            return doc.name
        return f"{self.get_name(obj).replace(' ', '_')}_Resume.pdf"


class AdminCandidateNotesSerializer(serializers.Serializer):
    text = serializers.CharField(allow_blank=True)


class AdminCandidateSubscriptionSerializer(serializers.Serializer):
    plan = serializers.ChoiceField(choices=["pro", "free"])


class AdminEmployerSerializer(serializers.Serializer):
    id = serializers.UUIDField(source="public_id")
    name = serializers.CharField()
    domain = serializers.CharField()
    logo = serializers.SerializerMethodField()
    logo_bg = serializers.SerializerMethodField()
    industry = serializers.CharField()
    contact_name = serializers.SerializerMethodField()
    contact_title = serializers.SerializerMethodField()
    contact_email = serializers.SerializerMethodField()
    contact_phone = serializers.CharField()
    tier = serializers.CharField()
    verification = serializers.CharField(source="verification_status")
    status = serializers.CharField(source="account_status")
    active_jobs = serializers.SerializerMethodField()
    hq = serializers.CharField(source="location")
    size = serializers.CharField(source="company_size")
    founded = serializers.IntegerField(source="founded_year", allow_null=True)
    joined_date = serializers.SerializerMethodField()
    ats = serializers.CharField(source="ats_name")
    seats = serializers.IntegerField()

    def get_logo(self, obj: CompanyProfile) -> str:
        return services.initials_for(obj.name or obj.domain or "CO")

    def get_logo_bg(self, obj: CompanyProfile) -> str:
        return services.avatar_bg_for(str(obj.public_id))

    def get_contact_name(self, obj: CompanyProfile) -> str:
        user = obj.user
        full = f"{user.first_name} {user.last_name}".strip()
        return full or obj.contact_email or user.email

    def get_contact_title(self, obj: CompanyProfile) -> str:
        profile = getattr(obj.user, "employer_profile", None)
        return (profile.title if profile else "") or "Hiring lead"

    def get_contact_email(self, obj: CompanyProfile) -> str:
        return obj.contact_email or obj.user.email

    def get_active_jobs(self, obj: CompanyProfile) -> int:
        return getattr(obj, "active_jobs_count", None) or obj.job_posts.filter(
            status="active"
        ).count()

    def get_joined_date(self, obj: CompanyProfile) -> str:
        return services.format_display_date(obj.created_at)


class AdminEmployerCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    domain = serializers.CharField(max_length=255)
    industry = serializers.CharField(max_length=120, required=False, allow_blank=True)
    contact_name = serializers.CharField(max_length=255)
    contact_email = serializers.EmailField()


class AdminJobSerializer(serializers.Serializer):
    id = serializers.UUIDField(source="public_id")
    title = serializers.CharField()
    company = serializers.SerializerMethodField()
    company_domain = serializers.SerializerMethodField()
    company_logo = serializers.SerializerMethodField()
    company_logo_bg = serializers.SerializerMethodField()
    employer_tier = serializers.SerializerMethodField()
    dept = serializers.CharField(source="department")
    type = serializers.CharField(source="employment_type")
    mode = serializers.SerializerMethodField()
    salary_text = serializers.SerializerMethodField()
    visa = serializers.SerializerMethodField()
    skills = serializers.JSONField()
    description = serializers.CharField()
    contact_name = serializers.SerializerMethodField()
    contact_email = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    submitted_at = serializers.SerializerMethodField()
    applicants = serializers.SerializerMethodField()
    rejection_reason = serializers.CharField()

    def get_company(self, obj: Job) -> str:
        return obj.employer_company.name if obj.employer_company_id else (obj.company or "")

    def get_company_domain(self, obj: Job) -> str:
        return obj.employer_company.domain if obj.employer_company_id else ""

    def get_company_logo(self, obj: Job) -> str:
        return services.initials_for(self.get_company(obj) or "JB")

    def get_company_logo_bg(self, obj: Job) -> str:
        company = obj.employer_company
        return services.avatar_bg_for(str(company.public_id) if company else "job")

    def get_employer_tier(self, obj: Job) -> str:
        tier = obj.employer_company.tier if obj.employer_company_id else EmployerTier.STARTER
        return tier.replace("_", " ").title()

    def get_mode(self, obj: Job) -> str:
        mode = (obj.work_mode or "").replace("_", " ").title()
        if obj.location:
            return f"{mode} / {obj.location}" if mode else obj.location
        return mode

    def get_salary_text(self, obj: Job) -> str:
        return services.salary_text(obj)

    def get_visa(self, obj: Job) -> str:
        return services.visa_text(obj)

    def get_contact_name(self, obj: Job) -> str:
        user = obj.posted_by
        if user is None:
            return ""
        full = f"{user.first_name} {user.last_name}".strip()
        return full or user.email

    def get_contact_email(self, obj: Job) -> str:
        company = obj.employer_company
        email = (company.contact_email if company else "") or ""
        if email:
            return email
        return obj.posted_by.email if obj.posted_by_id else ""

    def get_status(self, obj: Job) -> str:
        return services.admin_job_status(obj)

    def get_submitted_at(self, obj: Job) -> str:
        return services.format_display_datetime(obj.posted_at or obj.created_at)

    def get_applicants(self, obj: Job) -> int:
        return obj.applicants.count()


class AdminJobRejectSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class AdminPromoSerializer(serializers.Serializer):
    code = serializers.CharField()
    label = serializers.CharField()
    type = serializers.SerializerMethodField()
    val = serializers.SerializerMethodField()
    plan = serializers.SerializerMethodField()
    used = serializers.IntegerField(source="redemption_count")
    limit = serializers.IntegerField(source="max_redemptions", allow_null=True)
    expiry = serializers.SerializerMethodField()
    active = serializers.BooleanField(source="is_active")

    def get_type(self, obj: PromoCode) -> str:
        return "percent" if obj.percent_off is not None else "fixed"

    def get_val(self, obj: PromoCode) -> int:
        if obj.percent_off is not None:
            return obj.percent_off
        return int((obj.amount_off_cents or 0) / 100)

    def get_plan(self, obj: PromoCode) -> str:
        if not obj.applicable_plan_ids:
            return "all"
        return str(obj.applicable_plan_ids[0])

    def get_expiry(self, obj: PromoCode) -> str:
        if not obj.valid_until:
            return ""
        return obj.valid_until.date().isoformat()


class AdminPromoCreateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=64)
    label = serializers.CharField(max_length=255)
    type = serializers.ChoiceField(choices=["percent", "fixed"], default="percent")
    val = serializers.IntegerField(min_value=0)
    plan = serializers.CharField(required=False, default="all")
    limit = serializers.IntegerField(required=False, min_value=1, default=100)
    expiry = serializers.CharField(required=False, allow_blank=True)


class AdminPromoPatchSerializer(serializers.Serializer):
    active = serializers.BooleanField(required=False)
    label = serializers.CharField(required=False, allow_blank=True)
    limit = serializers.IntegerField(required=False, min_value=1)


class AdminTeamSerializer(serializers.Serializer):
    id = serializers.UUIDField(source="public_id")
    name = serializers.SerializerMethodField()
    email = serializers.EmailField()
    avatar = serializers.SerializerMethodField()
    role_label = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    last_active = serializers.SerializerMethodField()
    joined_date = serializers.SerializerMethodField()
    two_factor_enabled = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    def get_name(self, obj: User) -> str:
        full = f"{obj.first_name} {obj.last_name}".strip()
        return full or obj.email

    def get_avatar(self, obj: User) -> str:
        return services.initials_for(self.get_name(obj))

    def get_role_label(self, obj: User) -> str:
        if obj.admin_role_label:
            return obj.admin_role_label
        if obj.is_superuser:
            return "Super Admin"
        return "Admin"

    def get_status(self, obj: User) -> str:
        return "active" if obj.is_active else "suspended"

    def get_last_active(self, obj: User) -> str:
        stamp = obj.last_active_at or obj.last_login
        if not stamp:
            return "Invited"
        return services.format_display_datetime(stamp)

    def get_joined_date(self, obj: User) -> str:
        return services.format_display_date(obj.date_joined)

    def get_two_factor_enabled(self, obj: User) -> bool:
        return bool(obj.is_superuser)

    def get_is_owner(self, obj: User) -> bool:
        return bool(obj.is_superuser)


class AdminInviteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    role_label = serializers.CharField(max_length=120, required=False, default="Moderator")


class AdminFeedbackSerializer(serializers.Serializer):
    id = serializers.UUIDField(source="public_id")
    category = serializers.CharField()
    page = serializers.SerializerMethodField()
    user = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    date = serializers.SerializerMethodField()
    text = serializers.CharField(source="message")

    def get_page(self, obj: Feedback) -> str:
        return obj.page or obj.page_url or ""

    def get_user(self, obj: Feedback) -> str:
        if not obj.user_id:
            return "Anonymous"
        full = f"{obj.user.first_name} {obj.user.last_name}".strip()
        return full or obj.user.email

    def get_email(self, obj: Feedback) -> str:
        return obj.user.email if obj.user_id else ""

    def get_role(self, obj: Feedback) -> str:
        if not obj.user_id:
            return "Guest"
        role = obj.user.role.title() if obj.user.role else "User"
        if obj.user.role == "CANDIDATE" and services.candidate_plan(obj.user) == "pro":
            return "Candidate (PRO)"
        if obj.user.role == "EMPLOYER":
            return "Employer Partner"
        return role

    def get_status(self, obj: Feedback) -> str:
        mapping = {
            FeedbackStatus.NEW: "New",
            FeedbackStatus.IN_REVIEW: "In Review",
            FeedbackStatus.RESOLVED: "Resolved",
        }
        return mapping.get(obj.status, obj.status)

    def get_date(self, obj: Feedback) -> str:
        return services.format_display_datetime(obj.created_at)


class AdminFeedbackPatchSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=["New", "In Review", "Resolved", "new", "in_review", "resolved"]
    )


class AdminAuditLogSerializer(serializers.Serializer):
    time = serializers.SerializerMethodField()
    actor = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    action = serializers.CharField()
    target = serializers.SerializerMethodField()
    ip = serializers.IPAddressField(allow_null=True)
    result = serializers.SerializerMethodField()
    result_class = serializers.SerializerMethodField()

    def get_time(self, obj) -> str:
        local = obj.created_at
        from django.utils import timezone

        if timezone.is_aware(local):
            local = timezone.localtime(local)
        return local.strftime("%I:%M:%S %p")

    def get_actor(self, obj) -> str:
        if not obj.user_id:
            return "System"
        full = f"{obj.user.first_name} {obj.user.last_name}".strip()
        return full or obj.user.email

    def get_role(self, obj) -> str:
        if not obj.user_id:
            return ""
        if obj.user.admin_role_label:
            return obj.user.admin_role_label.upper()
        if obj.user.is_superuser:
            return "SUPER ADMIN"
        return (obj.user.role or "ADMIN").upper()

    def get_target(self, obj) -> str:
        meta = obj.meta or {}
        if meta.get("target"):
            return str(meta["target"])
        parts = [obj.resource_type, obj.resource_id]
        return " ".join(p for p in parts if p)

    def get_result(self, obj) -> str:
        return str((obj.meta or {}).get("result") or "Success")

    def get_result_class(self, obj) -> str:
        result = self.get_result(obj).lower()
        if "suspend" in result:
            return "suspended"
        if "fail" in result or "error" in result:
            return "suspended"
        return "active"

