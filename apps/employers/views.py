from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.core.exceptions import ConflictError, NotFoundError
from apps.core.pagination import StandardPageNumberPagination
from apps.core.query import query_get
from apps.core.responses import created_response, success_response
from apps.employers.models import CompanyProfile, EmployerJobStatus, EmployerProfile, JobApplicant
from apps.employers.permissions import IsEmployer
from apps.employers.serializers import (
    ApplicantShortlistSerializer,
    ApplicantStatusSerializer,
    CompanyProfileSerializer,
    EmployerJobPostSerializer,
    EmployerProfileSerializer,
    EmployerTalentSerializer,
    JobApplicantSerializer,
)
from apps.employers.services import candidate_match_score, job_candidate_matches
from apps.jobs.models import Job
from apps.jobs.portal import create_portal_job, portal_jobs_qs
from apps.profiles.models import ProfileSkill

User = get_user_model()


def _employer_profile(user) -> EmployerProfile:
    profile, _ = EmployerProfile.objects.get_or_create(user=user)
    return profile


def _company_profile(user) -> CompanyProfile:
    company, _ = CompanyProfile.objects.get_or_create(user=user)
    return company


def _owned_job(user, public_id) -> Job:
    job = (
        portal_jobs_qs()
        .filter(public_id=public_id, posted_by=user)
        .select_related("employer_company")
        .first()
    )
    if job is None:
        raise NotFoundError("Job post not found.")
    return job


def _owned_applicant(user, public_id) -> JobApplicant:
    applicant = (
        JobApplicant.objects.filter(
            public_id=public_id,
            job__posted_by=user,
        )
        .select_related("candidate", "resume", "job")
        .first()
    )
    if applicant is None:
        raise NotFoundError("Applicant not found.")
    return applicant


class EmployerAccountProfileView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer"])
    def get(self, request):
        serializer = EmployerProfileSerializer(_employer_profile(request.user))
        return success_response(data=serializer.data, message="Employer profile retrieved successfully.")

    @extend_schema(tags=["Employer"], request=EmployerProfileSerializer)
    def patch(self, request):
        serializer = EmployerProfileSerializer(
            _employer_profile(request.user),
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Employer profile updated successfully.")


class EmployerCompanyView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer"])
    def get(self, request):
        serializer = CompanyProfileSerializer(
            _company_profile(request.user), context={"request": request}
        )
        return success_response(data=serializer.data, message="Company profile retrieved successfully.")

    @extend_schema(tags=["Employer"], request=CompanyProfileSerializer)
    def patch(self, request):
        serializer = CompanyProfileSerializer(
            _company_profile(request.user),
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Company profile updated successfully.")


class EmployerCompanyLogoView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(tags=["Employer"])
    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"file": "A logo image file is required."})
        company = _company_profile(request.user)
        company.logo = upload
        company.save(update_fields=["logo", "updated_at"])
        return success_response(
            data=CompanyProfileSerializer(company, context={"request": request}).data,
            message="Company logo uploaded successfully.",
        )


class EmployerDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer"])
    def get(self, request):
        user = request.user
        jobs = portal_jobs_qs().filter(posted_by=user)
        active_jobs = jobs.filter(status=EmployerJobStatus.ACTIVE).count()
        draft_jobs = jobs.filter(status=EmployerJobStatus.DRAFT).count()
        pending_jobs = jobs.filter(status=EmployerJobStatus.PENDING_APPROVAL).count()
        applicants = JobApplicant.objects.filter(job__posted_by=user)
        return success_response(
            data={
                "active_jobs": active_jobs,
                "draft_jobs": draft_jobs,
                "pending_jobs": pending_jobs,
                "total_jobs": jobs.count(),
                "total_applicants": applicants.count(),
                "shortlisted_applicants": applicants.filter(shortlisted=True).count(),
                "new_applicants": applicants.filter(status="applied").count(),
            },
            message="Employer dashboard retrieved successfully.",
        )


class EmployerJobListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Jobs"])
    def get(self, request):
        qs = (
            portal_jobs_qs()
            .filter(posted_by=request.user)
            .select_related("employer_company")
        )
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = EmployerJobPostSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(tags=["Employer Jobs"], request=EmployerJobPostSerializer)
    def post(self, request):
        serializer = EmployerJobPostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = serializer.save(
            posted_by=request.user,
            employer_company=_company_profile(request.user),
            status=EmployerJobStatus.DRAFT,
        )
        return created_response(
            data=EmployerJobPostSerializer(job).data,
            message="Job post created successfully.",
        )


class EmployerJobDetailView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Jobs"])
    def get(self, request, public_id):
        job = _owned_job(request.user, public_id)
        return success_response(
            data=EmployerJobPostSerializer(job).data,
            message="Job post retrieved successfully.",
        )

    @extend_schema(tags=["Employer Jobs"], request=EmployerJobPostSerializer)
    def patch(self, request, public_id):
        job = _owned_job(request.user, public_id)
        serializer = EmployerJobPostSerializer(job, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Job post updated successfully.")

    @extend_schema(tags=["Employer Jobs"])
    def delete(self, request, public_id):
        job = _owned_job(request.user, public_id)
        if job.status == EmployerJobStatus.ACTIVE:
            raise ConflictError("Active job posts must be closed before deletion.")
        job.delete()
        return success_response(data={}, message="Job post deleted successfully.")


class EmployerJobPublishView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Jobs"])
    def post(self, request, public_id):
        job = _owned_job(request.user, public_id)
        company = job.employer_company
        if getattr(company, "account_status", None) == "suspended":
            raise ConflictError("Suspended employer accounts cannot publish jobs.")
        # Submit for admin approval; live only after admin approve.
        job.status = EmployerJobStatus.PENDING_APPROVAL
        job.rejection_reason = ""
        job.posted_at = timezone.now()
        job.closed_at = None
        job.is_active = False
        job.save(
            update_fields=[
                "status",
                "rejection_reason",
                "posted_at",
                "closed_at",
                "is_active",
                "updated_at",
            ]
        )
        return success_response(
            data=EmployerJobPostSerializer(job).data,
            message="Job post submitted for admin approval.",
        )


class EmployerJobCloseView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Jobs"])
    def post(self, request, public_id):
        job = _owned_job(request.user, public_id)
        job.status = EmployerJobStatus.CLOSED
        job.closed_at = timezone.now()
        job.is_active = False
        job.save(update_fields=["status", "closed_at", "is_active", "updated_at"])
        return success_response(data=EmployerJobPostSerializer(job).data, message="Job post closed.")


class EmployerJobReopenView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Jobs"])
    def post(self, request, public_id):
        job = _owned_job(request.user, public_id)
        # Reopening sends the listing back through admin approval.
        job.status = EmployerJobStatus.PENDING_APPROVAL
        job.closed_at = None
        job.rejection_reason = ""
        job.is_active = False
        if job.posted_at is None:
            job.posted_at = timezone.now()
        job.save(
            update_fields=[
                "status",
                "closed_at",
                "posted_at",
                "rejection_reason",
                "is_active",
                "updated_at",
            ]
        )
        return success_response(
            data=EmployerJobPostSerializer(job).data,
            message="Job post reopened and submitted for approval.",
        )


class EmployerJobDuplicateView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Jobs"])
    def post(self, request, public_id):
        source = _owned_job(request.user, public_id)
        clone = create_portal_job(
            posted_by=source.posted_by,
            employer_company=source.employer_company,
            title=f"{source.title} (Copy)",
            description=source.description,
            location=source.location,
            country=source.country,
            region=source.region,
            work_mode=source.work_mode,
            employment_type=source.employment_type,
            experience_level=source.experience_level,
            salary_min=source.salary_min,
            salary_max=source.salary_max,
            currency=source.currency,
            h1b_available=source.h1b_available,
            e_verify=source.e_verify,
            requires_clearance=source.requires_clearance,
            status=EmployerJobStatus.DRAFT,
            url=source.url,
            skills=list(source.skills or []),
            department=source.department,
        )
        return created_response(
            data=EmployerJobPostSerializer(clone).data,
            message="Job post duplicated successfully.",
        )


class EmployerJobMatchesView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Jobs"])
    def get(self, request, public_id):
        job = _owned_job(request.user, public_id)
        return success_response(
            data={"matches": job_candidate_matches(job)},
            message="Candidate matches retrieved successfully.",
        )


class EmployerApplicantListView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Applicants"])
    def get(self, request, public_id=None):
        qs = JobApplicant.objects.filter(job__posted_by=request.user).select_related(
            "candidate", "resume", "job"
        )
        job_id = (
            public_id
            or request.query_params.get("job_id")
            or request.query_params.get("jobId")
        )
        if job_id:
            qs = qs.filter(job__public_id=job_id)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = JobApplicantSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class EmployerApplicantDetailView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Applicants"])
    def get(self, request, public_id):
        applicant = _owned_applicant(request.user, public_id)
        return success_response(
            data=JobApplicantSerializer(applicant).data,
            message="Applicant retrieved successfully.",
        )


class EmployerApplicantStatusView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Applicants"], request=ApplicantStatusSerializer)
    def patch(self, request, public_id):
        applicant = _owned_applicant(request.user, public_id)
        serializer = ApplicantStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        applicant.status = serializer.validated_data["status"]
        applicant.save(update_fields=["status", "updated_at"])
        return success_response(
            data=JobApplicantSerializer(applicant).data,
            message="Applicant status updated successfully.",
        )


class EmployerApplicantShortlistView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Applicants"], request=ApplicantShortlistSerializer)
    def post(self, request, public_id):
        applicant = _owned_applicant(request.user, public_id)
        serializer = ApplicantShortlistSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        applicant.shortlisted = serializer.validated_data["shortlisted"]
        if applicant.shortlisted and applicant.status == "applied":
            applicant.status = "shortlisted"
        applicant.save(update_fields=["shortlisted", "status", "updated_at"])
        return success_response(
            data=JobApplicantSerializer(applicant).data,
            message="Applicant shortlist updated successfully.",
        )


class EmployerApplicantResumeView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Applicants"])
    def get(self, request, public_id):
        applicant = _owned_applicant(request.user, public_id)
        if applicant.resume_id is None:
            raise NotFoundError("Resume not attached to this application.")
        resume = applicant.resume
        url = resume.file.url if resume.file else ""
        if url and request:
            url = request.build_absolute_uri(url)
        return success_response(
            data={
                "resume_id": str(resume.public_id),
                "name": resume.name,
                "url": url,
                "mime_type": resume.mime_type,
            },
            message="Applicant resume retrieved successfully.",
        )


class EmployerTalentSearchView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

    @extend_schema(tags=["Employer Talent"])
    def get(self, request):
        search = (query_get(request, "search", "q") or "").strip()
        work_auth = (query_get(request, "work_auth", "visa") or "").strip().lower()
        experience = (query_get(request, "experience") or "").strip()
        work_mode = (query_get(request, "work_mode", "mode") or "").strip().lower()

        qs = (
            User.objects.filter(
                role=UserRole.CANDIDATE,
                is_active=True,
                moderation_status="active",
            )
            .select_related("profile", "onboarding")
            .prefetch_related("experiences", "profile_skills__skill")
        )
        if search:
            qs = qs.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(profile__headline__icontains=search)
            )
        if work_auth:
            qs = qs.filter(
                Q(profile__work_auth_type__icontains=work_auth)
                | Q(profile__work_authorization__name__icontains=work_auth)
            )
        if work_mode == "remote":
            qs = qs.filter(profile__remote_ok__iexact="yes")

        company = _company_profile(request.user)
        sample_job = (
            portal_jobs_qs()
            .filter(posted_by=request.user)
            .exclude(status=EmployerJobStatus.DRAFT)
            .order_by("-created_at")
            .first()
        )
        if sample_job is None:
            sample_job = Job(
                title=company.industry or "Software Engineer",
                description=company.description or company.industry or "",
                employer_company=company,
                posted_by=request.user,
            )

        rows = []
        for candidate in qs[:200]:
            profile = getattr(candidate, "profile", None)
            onboarding = getattr(candidate, "onboarding", None)
            years = getattr(onboarding, "years_of_experience", None)
            if experience:
                try:
                    min_years = int("".join(ch for ch in experience if ch.isdigit()) or "0")
                    if years is not None and years < min_years:
                        continue
                except ValueError:
                    pass
            score = candidate_match_score(sample_job, candidate)
            skills = list(
                ProfileSkill.objects.filter(user=candidate).values_list(
                    "skill__name", flat=True
                )[:8]
            )
            visa = ""
            if profile:
                visa = profile.work_auth_type or getattr(
                    getattr(profile, "work_authorization", None), "name", ""
                )
            full_name = f"{candidate.first_name} {candidate.last_name}".strip() or candidate.email
            seed = sum(ord(ch) for ch in str(candidate.public_id))
            palette = [
                "#2563eb",
                "#7c3aed",
                "#059669",
                "#d97706",
                "#db2777",
                "#0284c7",
            ]
            rows.append(
                {
                    "id": candidate.public_id,
                    "name": full_name,
                    "verified": bool(candidate.email_verified_at),
                    "experience": f"{years} years" if years is not None else "Experience n/a",
                    "role": (profile.headline if profile else "") or "Candidate",
                    "score": score,
                    "score_label": "Strong match" if score >= 75 else "Potential match",
                    "visa": visa or "Not specified",
                    "visa_key": (visa or "unknown").lower().replace(" ", "_")[:32],
                    "status": "available",
                    "avatar_bg": palette[seed % len(palette)],
                    "skills": skills,
                }
            )
        rows.sort(key=lambda item: item["score"], reverse=True)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(rows, request, view=self)
        return paginator.get_paginated_response(
            EmployerTalentSerializer(page, many=True).data,
            message="Talent search results retrieved successfully.",
        )
