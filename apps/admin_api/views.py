from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.crypto import get_random_string
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from apps.accounts.models import AccountModerationStatus, UserRole
from apps.admin_api import services
from apps.admin_api.permissions import IsPlatformAdmin
from apps.admin_api.serializers import (
    AdminAuditLogSerializer,
    AdminCandidateDetailSerializer,
    AdminCandidateListSerializer,
    AdminCandidateNotesSerializer,
    AdminCandidateSubscriptionSerializer,
    AdminEmployerCreateSerializer,
    AdminEmployerSerializer,
    AdminFeedbackPatchSerializer,
    AdminFeedbackSerializer,
    AdminInviteSerializer,
    AdminJobRejectSerializer,
    AdminJobSerializer,
    AdminPromoCreateSerializer,
    AdminPromoPatchSerializer,
    AdminPromoSerializer,
    AdminTeamSerializer,
)
from apps.audit.models import AuditLog
from apps.billing.models import PromoCode, Subscription, SubscriptionStatus
from apps.billing.services import get_plan_by_code
from apps.core.exceptions import ConflictError, NotFoundError
from apps.core.pagination import StandardPageNumberPagination
from apps.core.query import query_get
from apps.core.responses import created_response, success_response
from apps.dashboard.models import Feedback, FeedbackStatus
from apps.employers.models import (
    CompanyProfile,
    EmployerAccountStatus,
    EmployerJobStatus,
    EmployerProfile,
    EmployerTier,
    EmployerVerificationStatus,
)
from apps.jobs.models import Job
from apps.jobs.portal import portal_jobs_qs
from apps.sources.models import JobSource
from apps.sources.serializers import JobSourceSerializer

User = get_user_model()


def _candidate(public_id) -> User:
    user = (
        User.objects.filter(public_id=public_id, role=UserRole.CANDIDATE)
        .select_related("profile", "onboarding")
        .first()
    )
    if user is None:
        raise NotFoundError("Candidate not found.")
    return user


def _company(public_id) -> CompanyProfile:
    company = (
        CompanyProfile.objects.filter(public_id=public_id)
        .select_related("user", "user__employer_profile")
        .first()
    )
    if company is None:
        raise NotFoundError("Employer not found.")
    return services.ensure_company_domain(company)


def _job(public_id) -> Job:
    job = (
        portal_jobs_qs()
        .filter(public_id=public_id)
        .select_related("employer_company", "posted_by")
        .first()
    )
    if job is None:
        raise NotFoundError("Job post not found.")
    return job


def _promo(code: str) -> PromoCode:
    promo = PromoCode.objects.filter(code__iexact=code).first()
    if promo is None:
        raise NotFoundError("Promo code not found.")
    return promo


def _feedback_status(raw: str) -> str:
    normalized = (raw or "").strip().lower().replace(" ", "_")
    mapping = {
        "new": FeedbackStatus.NEW,
        "in_review": FeedbackStatus.IN_REVIEW,
        "resolved": FeedbackStatus.RESOLVED,
    }
    if normalized not in mapping:
        raise ValidationError({"status": "Status must be New, In Review, or Resolved."})
    return mapping[normalized]


class AdminDashboardView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin"])
    def get(self, request):
        return success_response(
            data=services.dashboard_metrics(),
            message="Admin dashboard retrieved successfully.",
        )


class AdminCandidateListView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Candidates"])
    def get(self, request):
        qs = User.objects.filter(role=UserRole.CANDIDATE).select_related("profile")
        status_value = (query_get(request, "status") or "").strip().lower()
        if status_value and status_value != "all":
            qs = qs.filter(moderation_status=status_value)
        plan = (query_get(request, "plan") or "").strip().lower()
        search = (query_get(request, "search", "q") or "").strip()
        if search:
            qs = qs.filter(
                Q(email__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(profile__headline__icontains=search)
            )
        qs = qs.order_by("-date_joined")
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        rows = AdminCandidateListSerializer(page, many=True).data
        if plan in ("pro", "free"):
            rows = [row for row in rows if row.get("plan") == plan]
        return paginator.get_paginated_response(
            rows, message="Candidates retrieved successfully."
        )


class AdminCandidateDetailView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Candidates"])
    def get(self, request, public_id):
        candidate = _candidate(public_id)
        return success_response(
            data=AdminCandidateDetailSerializer(candidate).data,
            message="Candidate retrieved successfully.",
        )


class AdminCandidateSuspendView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Candidates"])
    def post(self, request, public_id):
        candidate = _candidate(public_id)
        services.set_moderation(candidate, AccountModerationStatus.SUSPENDED)
        services.audit(
            request,
            action="Suspended Candidate",
            resource_type="candidate",
            resource_id=str(candidate.public_id),
            meta={
                "target": f"{candidate.first_name} {candidate.last_name} ({candidate.email})".strip(),
                "result": "Suspended",
            },
            result="Suspended",
        )
        return success_response(
            data=AdminCandidateListSerializer(candidate).data,
            message="Candidate suspended.",
        )


class AdminCandidateReactivateView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Candidates"])
    def post(self, request, public_id):
        candidate = _candidate(public_id)
        services.set_moderation(candidate, AccountModerationStatus.ACTIVE)
        services.audit(
            request,
            action="Reactivated Candidate",
            resource_type="candidate",
            resource_id=str(candidate.public_id),
            meta={"target": candidate.email},
        )
        return success_response(
            data=AdminCandidateListSerializer(candidate).data,
            message="Candidate reactivated.",
        )


class AdminCandidateClearFlagView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Candidates"])
    def post(self, request, public_id):
        candidate = _candidate(public_id)
        services.set_moderation(candidate, AccountModerationStatus.ACTIVE)
        services.audit(
            request,
            action="Cleared Candidate Flag",
            resource_type="candidate",
            resource_id=str(candidate.public_id),
            meta={"target": candidate.email},
        )
        return success_response(
            data=AdminCandidateListSerializer(candidate).data,
            message="Candidate flag cleared.",
        )


class AdminCandidateNotesView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Candidates"], request=AdminCandidateNotesSerializer)
    def put(self, request, public_id):
        candidate = _candidate(public_id)
        serializer = AdminCandidateNotesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        candidate.admin_notes = serializer.validated_data["text"]
        candidate.save(update_fields=["admin_notes"])
        return success_response(
            data={"text": candidate.admin_notes},
            message="Admin notes saved.",
        )


class AdminCandidateSubscriptionView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Candidates"], request=AdminCandidateSubscriptionSerializer)
    def post(self, request, public_id):
        candidate = _candidate(public_id)
        serializer = AdminCandidateSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan_code = serializer.validated_data["plan"]
        with transaction.atomic():
            Subscription.objects.filter(
                user=candidate,
                status__in=[
                    SubscriptionStatus.ACTIVE,
                    SubscriptionStatus.TRIALING,
                    SubscriptionStatus.PAST_DUE,
                ],
            ).update(status=SubscriptionStatus.CANCELLED, cancelled_at=timezone.now())
            if plan_code == "pro":
                plan = get_plan_by_code("PRO")
                Subscription.objects.create(
                    user=candidate,
                    plan=plan,
                    status=SubscriptionStatus.ACTIVE,
                    current_period_start=timezone.now(),
                    current_period_end=timezone.now() + timedelta(days=30),
                )
                action = "Granted PRO Candidate Subscription"
            else:
                try:
                    plan = get_plan_by_code("FREE")
                except NotFoundError:
                    plan = None
                if plan is not None:
                    Subscription.objects.create(
                        user=candidate,
                        plan=plan,
                        status=SubscriptionStatus.ACTIVE,
                        current_period_start=timezone.now(),
                        current_period_end=None,
                    )
                action = "Revoked PRO Candidate Subscription"
        services.audit(
            request,
            action=action,
            resource_type="candidate",
            resource_id=str(candidate.public_id),
            meta={"target": f"{candidate.first_name} {candidate.last_name} ({candidate.email})".strip()},
        )
        return success_response(
            data=AdminCandidateListSerializer(candidate).data,
            message="Candidate subscription updated.",
        )


class AdminEmployerListCreateView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Employers"])
    def get(self, request):
        qs = services.annotate_active_jobs(
            CompanyProfile.objects.select_related("user", "user__employer_profile")
        )
        verification = (query_get(request, "verification") or "").strip().lower()
        if verification and verification != "all":
            qs = qs.filter(verification_status=verification)
        status_value = (query_get(request, "status") or "").strip().lower()
        if status_value and status_value != "all":
            qs = qs.filter(account_status=status_value)
        search = (query_get(request, "search", "q") or "").strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(domain__icontains=search)
                | Q(industry__icontains=search)
                | Q(contact_email__icontains=search)
                | Q(user__email__icontains=search)
            )
        qs = qs.order_by("-created_at")
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(
            AdminEmployerSerializer(page, many=True).data,
            message="Employers retrieved successfully.",
        )

    @extend_schema(tags=["Admin Employers"], request=AdminEmployerCreateSerializer)
    def post(self, request):
        serializer = AdminEmployerCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        email = data["contact_email"].strip().lower()
        if User.objects.filter(email=email).exists():
            raise ConflictError("An account with this contact email already exists.")
        names = data["contact_name"].strip().split(None, 1)
        first_name = names[0] if names else ""
        last_name = names[1] if len(names) > 1 else ""
        with transaction.atomic():
            user = User.objects.create_user(
                email=email,
                password=get_random_string(20),
                first_name=first_name,
                last_name=last_name,
                role=UserRole.EMPLOYER,
                is_active=True,
            )
            EmployerProfile.objects.create(user=user, title="Hiring lead")
            company = CompanyProfile.objects.create(
                user=user,
                name=data["name"],
                domain=data["domain"].strip().lower(),
                website=f"https://{data['domain'].strip().lower()}" if data["domain"] else "",
                industry=data.get("industry") or "",
                contact_email=email,
                verification_status=EmployerVerificationStatus.PENDING,
                account_status=EmployerAccountStatus.PENDING,
                tier=EmployerTier.STARTER,
                seats=1,
            )
        services.audit(
            request,
            action="Created Employer Account",
            resource_type="employer",
            resource_id=str(company.public_id),
            meta={"target": f"{company.name} ({company.domain})"},
        )
        company = services.annotate_active_jobs(
            CompanyProfile.objects.filter(pk=company.pk)
        ).select_related("user", "user__employer_profile").get()
        return created_response(
            data=AdminEmployerSerializer(company).data,
            message="Employer created successfully.",
        )


class AdminEmployerDetailView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Employers"])
    def get(self, request, public_id):
        company = _company(public_id)
        company = services.annotate_active_jobs(
            CompanyProfile.objects.filter(pk=company.pk)
        ).select_related("user", "user__employer_profile").get()
        jobs = (
            portal_jobs_qs()
            .filter(employer_company=company)
            .select_related("employer_company", "posted_by")
            .order_by("-created_at")
        )
        return success_response(
            data={
                "employer": AdminEmployerSerializer(company).data,
                "jobs": AdminJobSerializer(jobs, many=True).data,
            },
            message="Employer retrieved successfully.",
        )


class AdminEmployerVerifyView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Employers"])
    def post(self, request, public_id):
        company = services.verify_employer(_company(public_id))
        services.audit(
            request,
            action="Verified Employer Account",
            resource_type="employer",
            resource_id=str(company.public_id),
            meta={"target": f"{company.name} ({company.domain})"},
        )
        company = services.annotate_active_jobs(
            CompanyProfile.objects.filter(pk=company.pk)
        ).select_related("user", "user__employer_profile").get()
        return success_response(
            data=AdminEmployerSerializer(company).data,
            message="Employer verified.",
        )


class AdminEmployerSuspendView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Employers"])
    def post(self, request, public_id):
        company = services.suspend_employer(_company(public_id))
        services.audit(
            request,
            action="Suspended Employer Account",
            resource_type="employer",
            resource_id=str(company.public_id),
            meta={"target": f"{company.name} ({company.domain})", "result": "Suspended"},
            result="Suspended",
        )
        company = services.annotate_active_jobs(
            CompanyProfile.objects.filter(pk=company.pk)
        ).select_related("user", "user__employer_profile").get()
        return success_response(
            data=AdminEmployerSerializer(company).data,
            message="Employer suspended.",
        )


class AdminEmployerReactivateView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Employers"])
    def post(self, request, public_id):
        company = services.reactivate_employer(_company(public_id))
        services.audit(
            request,
            action="Reactivated Employer Account",
            resource_type="employer",
            resource_id=str(company.public_id),
            meta={"target": f"{company.name} ({company.domain})"},
        )
        company = services.annotate_active_jobs(
            CompanyProfile.objects.filter(pk=company.pk)
        ).select_related("user", "user__employer_profile").get()
        return success_response(
            data=AdminEmployerSerializer(company).data,
            message="Employer reactivated.",
        )


class AdminJobListView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Jobs"])
    def get(self, request):
        qs = portal_jobs_qs().select_related("employer_company", "posted_by").exclude(
            status=EmployerJobStatus.DRAFT
        )
        status_value = (query_get(request, "status") or "").strip().lower()
        if status_value and status_value != "all":
            if status_value == "approved":
                qs = qs.filter(status=EmployerJobStatus.ACTIVE)
            elif status_value == "pending_approval":
                qs = qs.filter(status=EmployerJobStatus.PENDING_APPROVAL)
            elif status_value == "rejected":
                qs = qs.filter(status=EmployerJobStatus.REJECTED)
            elif status_value == "paused":
                qs = qs.filter(status=EmployerJobStatus.PAUSED)
            else:
                qs = qs.filter(status=status_value)
        dept = (query_get(request, "dept", "department") or "").strip()
        if dept and dept.lower() != "all":
            qs = qs.filter(department__icontains=dept)
        search = (query_get(request, "search", "q") or "").strip()
        if search:
            qs = qs.filter(
                Q(title__icontains=search)
                | Q(employer_company__name__icontains=search)
                | Q(employer_company__domain__icontains=search)
                | Q(company__icontains=search)
            )
        qs = qs.order_by("-created_at")
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(
            AdminJobSerializer(page, many=True).data,
            message="Jobs retrieved successfully.",
        )


class AdminJobApproveView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Jobs"])
    def post(self, request, public_id):
        job = _job(public_id)
        job.status = EmployerJobStatus.ACTIVE
        job.rejection_reason = ""
        job.reviewed_at = timezone.now()
        job.reviewed_by = request.user
        job.is_active = True
        if job.posted_at is None:
            job.posted_at = timezone.now()
        job.save(
            update_fields=[
                "status",
                "rejection_reason",
                "reviewed_at",
                "reviewed_by",
                "posted_at",
                "is_active",
                "updated_at",
            ]
        )
        company_name = (
            job.employer_company.name if job.employer_company_id else (job.company or "")
        )
        services.audit(
            request,
            action="Approved Employer Job",
            resource_type="employer_job",
            resource_id=str(job.public_id),
            meta={"target": f"{job.title} @ {company_name}"},
        )
        return success_response(
            data=AdminJobSerializer(job).data,
            message="Job approved and live.",
        )


class AdminJobRejectView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Jobs"], request=AdminJobRejectSerializer)
    def post(self, request, public_id):
        job = _job(public_id)
        serializer = AdminJobRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data.get("reason") or "Needs revision"
        job.status = EmployerJobStatus.REJECTED
        job.rejection_reason = reason
        job.reviewed_at = timezone.now()
        job.reviewed_by = request.user
        job.closed_at = None
        job.is_active = False
        job.save(
            update_fields=[
                "status",
                "rejection_reason",
                "reviewed_at",
                "reviewed_by",
                "closed_at",
                "is_active",
                "updated_at",
            ]
        )
        company_name = (
            job.employer_company.name if job.employer_company_id else (job.company or "")
        )
        services.audit(
            request,
            action="Rejected Employer Job",
            resource_type="employer_job",
            resource_id=str(job.public_id),
            meta={"target": f"{job.title} @ {company_name}", "result": "Rejected"},
            result="Rejected",
        )
        return success_response(
            data=AdminJobSerializer(job).data,
            message="Job rejected.",
        )


class AdminPromoListCreateView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Promotions"])
    def get(self, request):
        qs = PromoCode.objects.all().order_by("-created_at")
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(
            AdminPromoSerializer(page, many=True).data,
            message="Promo codes retrieved successfully.",
        )

    @extend_schema(tags=["Admin Promotions"], request=AdminPromoCreateSerializer)
    def post(self, request):
        serializer = AdminPromoCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if PromoCode.objects.filter(code__iexact=data["code"]).exists():
            raise ConflictError("Promo code already exists.")
        promo = services.create_promo(
            code=data["code"],
            label=data["label"],
            promo_type=data["type"],
            val=data["val"],
            limit=data.get("limit"),
            expiry=data.get("expiry"),
            plan=data.get("plan") or "all",
        )
        services.audit(
            request,
            action="Created Promo Code",
            resource_type="promo",
            resource_id=promo.code,
            meta={"target": promo.code},
        )
        return created_response(
            data=AdminPromoSerializer(promo).data,
            message="Promo code created successfully.",
        )


class AdminPromoDetailView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Promotions"], request=AdminPromoPatchSerializer)
    def patch(self, request, code):
        promo = _promo(code)
        serializer = AdminPromoPatchSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        fields = []
        if "active" in data:
            promo.is_active = data["active"]
            fields.append("is_active")
        if "label" in data:
            promo.label = data["label"]
            fields.append("label")
        if "limit" in data:
            promo.max_redemptions = data["limit"]
            fields.append("max_redemptions")
        if fields:
            fields.append("updated_at")
            promo.save(update_fields=fields)
        services.audit(
            request,
            action="Updated Promo Code",
            resource_type="promo",
            resource_id=promo.code,
            meta={"target": promo.code, "active": promo.is_active},
        )
        return success_response(
            data=AdminPromoSerializer(promo).data,
            message="Promo code updated successfully.",
        )


class AdminTeamListCreateView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Team"])
    def get(self, request):
        qs = User.objects.filter(
            Q(role=UserRole.ADMIN) | Q(is_staff=True)
        ).order_by("date_joined")
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(
            AdminTeamSerializer(page, many=True).data,
            message="Admin team retrieved successfully.",
        )

    @extend_schema(tags=["Admin Team"], request=AdminInviteSerializer)
    def post(self, request):
        serializer = AdminInviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        email = data["email"].strip().lower()
        if User.objects.filter(email=email).exists():
            raise ConflictError("An account with this email already exists.")
        names = data["name"].strip().split(None, 1)
        user = User.objects.create_user(
            email=email,
            password=get_random_string(20),
            first_name=names[0] if names else "",
            last_name=names[1] if len(names) > 1 else "",
            role=UserRole.ADMIN,
            is_staff=True,
            is_active=True,
            admin_role_label=data.get("role_label") or "Moderator",
        )
        services.audit(
            request,
            action="Invited Admin User",
            resource_type="admin_user",
            resource_id=str(user.public_id),
            meta={"target": f"{data['name']} ({email})"},
        )
        return created_response(
            data=AdminTeamSerializer(user).data,
            message="Admin invited successfully.",
        )


class AdminFeedbackListView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Feedback"])
    def get(self, request):
        qs = Feedback.objects.select_related("user").all()
        status_value = (query_get(request, "status") or "").strip()
        if status_value and status_value.lower() != "all":
            qs = qs.filter(status=_feedback_status(status_value))
        qs = qs.order_by("-created_at")
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(
            AdminFeedbackSerializer(page, many=True).data,
            message="Feedback retrieved successfully.",
        )


class AdminFeedbackDetailView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Feedback"], request=AdminFeedbackPatchSerializer)
    def patch(self, request, public_id):
        item = Feedback.objects.filter(public_id=public_id).select_related("user").first()
        if item is None:
            raise NotFoundError("Feedback not found.")
        serializer = AdminFeedbackPatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item.status = _feedback_status(serializer.validated_data["status"])
        item.save(update_fields=["status", "updated_at"])
        services.audit(
            request,
            action="Updated Feedback Status",
            resource_type="feedback",
            resource_id=str(item.public_id),
            meta={"target": item.category, "status": item.status},
        )
        return success_response(
            data=AdminFeedbackSerializer(item).data,
            message="Feedback updated successfully.",
        )


class AdminAuditLogListView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Audit"])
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


class AdminSourceSyncView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Sources"])
    def post(self, request, public_id):
        source = JobSource.objects.filter(public_id=public_id).first()
        if source is None:
            raise NotFoundError("Job source not found.")
        source.last_synced_at = timezone.now()
        source.health_status = "healthy"
        source.save(update_fields=["last_synced_at", "health_status", "updated_at"])
        services.audit(
            request,
            action="Force Synced Job Source",
            resource_type="job_source",
            resource_id=str(source.public_id),
            meta={"target": source.name},
        )
        return success_response(
            data=JobSourceSerializer(source).data,
            message="Job source sync triggered.",
        )


class AdminSourceRefreshView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Admin Sources"])
    def post(self, request):
        updated = JobSource.objects.filter(status="active").update(
            last_synced_at=timezone.now(),
            health_status="healthy",
        )
        services.audit(
            request,
            action="Ingestion Cycle Completed",
            resource_type="job_source",
            meta={"target": f"{updated}/{updated} Sources"},
        )
        return success_response(
            data={"synced": updated},
            message="All active sources refreshed.",
        )
