from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.core.exceptions import NotFoundError
from apps.core.pagination import StandardPageNumberPagination
from apps.core.query import query_get
from apps.core.responses import accepted_response, created_response, success_response
from apps.jobs.filters import apply_job_filters, recommended_jobs_for
from apps.jobs.models import Company, Job, JobBookmark, JobView, RecommendationSnapshot, SavedSearch
from apps.jobs.portal import candidate_visible_jobs_qs
from apps.jobs.serializers import (
    ApplyFromJobSerializer,
    CompanySerializer,
    JobSerializer,
    SavedSearchAlertSerializer,
    SavedSearchSerializer,
)


def _job(public_id) -> Job:
    job = (
        candidate_visible_jobs_qs(Job.objects.select_related("company_ref"))
        .filter(public_id=public_id)
        .first()
    )
    if job is None:
        raise NotFoundError("Job not found.")
    return job


def _saved(user, public_id) -> SavedSearch:
    obj = SavedSearch.objects.filter(user=user, public_id=public_id).first()
    if obj is None:
        raise NotFoundError("Saved search not found.")
    return obj


def _job_context(user, jobs):
    ids = set(
        JobBookmark.objects.filter(user=user, job__in=jobs).values_list("job_id", flat=True)
    )
    return {"bookmarked_ids": ids}


class JobListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request):
        qs = apply_job_filters(Job.objects.select_related("company_ref"), request)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = JobSerializer(page, many=True, context=_job_context(request.user, page))
        return paginator.get_paginated_response(serializer.data)


class RecommendedJobsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request):
        qs = recommended_jobs_for(request.user)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = JobSerializer(page, many=True, context=_job_context(request.user, page))
        return paginator.get_paginated_response(serializer.data)


class BookmarkListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request):
        jobs = candidate_visible_jobs_qs(
            Job.objects.filter(bookmarks__user=request.user).select_related("company_ref")
        )
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(jobs, request, view=self)
        serializer = JobSerializer(
            page, many=True, context={"bookmarked_ids": {job.id for job in page}}
        )
        return paginator.get_paginated_response(serializer.data)


class JobDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request, public_id):
        job = _job(public_id)
        return success_response(
            data=JobSerializer(job, context=_job_context(request.user, [job])).data,
            message="Job retrieved successfully.",
        )


class SimilarJobsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request, public_id):
        job = _job(public_id)
        qs = candidate_visible_jobs_qs(Job.objects.all()).exclude(pk=job.pk)
        if job.state:
            qs = qs.filter(state__iexact=job.state)
        elif job.platform:
            qs = qs.filter(platform__iexact=job.platform)
        qs = qs.select_related("company_ref")[:10]
        return success_response(
            data=JobSerializer(qs, many=True, context=_job_context(request.user, qs)).data,
            message="Similar jobs retrieved successfully.",
        )


class JobViewRecordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def post(self, request, public_id):
        job = _job(public_id)
        JobView.objects.create(user=request.user, job=job)
        return success_response(data={"job_id": str(job.public_id)}, message="Job view recorded.")


class JobBookmarkView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def post(self, request, public_id):
        job = _job(public_id)
        JobBookmark.objects.get_or_create(user=request.user, job=job)
        return success_response(data={"bookmarked": True}, message="Job bookmarked.")

    @extend_schema(tags=["Jobs"])
    def delete(self, request, public_id):
        job = _job(public_id)
        JobBookmark.objects.filter(user=request.user, job=job).delete()
        return success_response(data={"bookmarked": False}, message="Bookmark removed.")


class JobFiltersView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request):  # noqa: ARG002
        visible = candidate_visible_jobs_qs()
        platforms = list(
            visible.exclude(platform="")
            .values_list("platform", flat=True)
            .distinct()
            .order_by("platform")[:50]
        )
        states = list(
            visible.exclude(state="")
            .values_list("state", flat=True)
            .distinct()
            .order_by("state")[:50]
        )
        return success_response(
            data={
                "platforms": platforms,
                "states": states,
                "e_verified": ["yes", "no", "unknown"],
                "work_modes": ["remote", "hybrid", "onsite"],
            },
            message="Job filters retrieved.",
        )


class JobSearchSuggestionsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request):
        q = (query_get(request, "q", "search", "query") or "").strip()
        titles = []
        companies = []
        if q:
            visible = candidate_visible_jobs_qs()
            titles = list(
                visible.filter(title__icontains=q)
                .values_list("title", flat=True)
                .distinct()[:10]
            )
            companies = list(
                visible.filter(company__icontains=q)
                .values_list("company", flat=True)
                .distinct()[:10]
            )
        else:
            companies = []
        return success_response(
            data={"titles": titles, "companies": companies, "query": q},
            message="Search suggestions retrieved.",
        )


class JobCompanyView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request, public_id):
        job = _job(public_id)
        if job.company_ref_id:
            data = CompanySerializer(job.company_ref).data
        else:
            data = {"name": job.company}
        return success_response(data=data, message="Company retrieved successfully.")


class CandidateJobMatchView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request, public_id):
        job = _job(public_id)
        profile = getattr(request.user, "profile", None)
        score = 40
        reasons = []
        if profile and profile.headline and any(
            token.lower() in job.title.lower()
            for token in profile.headline.split()
            if len(token) > 3
        ):
            score += 25
            reasons.append("headline_title_overlap")
        prefs = getattr(request.user, "preferences", None)
        if prefs:
            work_codes = {c.upper() for c in prefs.work_models.values_list("code", flat=True)}
            if "REMOTE" in work_codes and (
                "remote" in (job.state or "").lower() or "remote" in (job.location or "").lower()
            ):
                score += 20
                reasons.append("work_model_match")
            if prefs.needs_sponsorship and (job.e_verified or "").lower() == "yes":
                score += 10
                reasons.append("sponsorship_available")
        score = min(score, 99)
        return success_response(
            data={
                "job_id": str(job.public_id),
                "match_percent": score,
                "reasons": reasons,
            },
            message="Candidate job match calculated.",
        )


class ApplyFromJobView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"], request=ApplyFromJobSerializer)
    def post(self, request, public_id):
        from apps.applications.services import create_application_from_job

        job = _job(public_id)
        serializer = ApplyFromJobSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = create_application_from_job(
            user=request.user,
            job=job,
            resume_id=serializer.validated_data.get("resume_id"),
            cover_letter_id=serializer.validated_data.get("cover_letter_id"),
        )
        from apps.applications.serializers import ApplicationSerializer

        return created_response(
            data=ApplicationSerializer(application).data,
            message="Application created successfully.",
        )


class CompanySearchView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request):
        query = (query_get(request, "query", "q", "search") or "").strip()
        qs = Company.objects.all()
        if query:
            qs = qs.filter(name__icontains=query)
        return success_response(
            data=CompanySerializer(qs[:20], many=True).data,
            message="Companies retrieved successfully.",
        )


class CompanySponsorshipView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Jobs"])
    def get(self, request, public_id):
        company = Company.objects.filter(public_id=public_id).first()
        if company is None:
            raise NotFoundError("Company not found.")
        return success_response(
            data={
                "company_id": str(company.public_id),
                "name": company.name,
                "h1b_sponsor": company.h1b_sponsor,
                "notes": company.sponsorship_notes,
            },
            message="Sponsorship information retrieved.",
        )


class SavedSearchListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Saved Searches"])
    def get(self, request):
        items = SavedSearch.objects.filter(user=request.user)
        return success_response(
            data=SavedSearchSerializer(items, many=True).data,
            message="Saved searches retrieved successfully.",
        )

    @extend_schema(tags=["Saved Searches"], request=SavedSearchSerializer)
    def post(self, request):
        serializer = SavedSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data)


class SavedSearchDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Saved Searches"])
    def get(self, request, public_id):
        return success_response(
            data=SavedSearchSerializer(_saved(request.user, public_id)).data,
            message="Saved search retrieved successfully.",
        )

    @extend_schema(tags=["Saved Searches"], request=SavedSearchSerializer)
    def patch(self, request, public_id):
        serializer = SavedSearchSerializer(
            _saved(request.user, public_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Saved search updated successfully.")

    @extend_schema(tags=["Saved Searches"])
    def delete(self, request, public_id):
        _saved(request.user, public_id).delete()
        return success_response(data={}, message="Saved search deleted successfully.")


class SavedSearchRunView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Saved Searches"])
    def post(self, request, public_id):
        saved = _saved(request.user, public_id)
        params = {"keywords": saved.keywords, **(saved.filters or {})}
        qs = apply_job_filters(Job.objects.select_related("company_ref"), params, from_request=False)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = JobSerializer(page, many=True, context=_job_context(request.user, page))
        return paginator.get_paginated_response(serializer.data)


class SavedSearchAlertView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Saved Searches"], request=SavedSearchAlertSerializer)
    def patch(self, request, public_id):
        serializer = SavedSearchAlertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        saved = _saved(request.user, public_id)
        for field, value in serializer.validated_data.items():
            setattr(saved, field, value)
        saved.save()
        return success_response(
            data=SavedSearchSerializer(saved).data, message="Alert settings updated."
        )


class RecommendationListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Recommendations"])
    def get(self, request):
        qs = recommended_jobs_for(request.user)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = JobSerializer(page, many=True, context=_job_context(request.user, page))
        return paginator.get_paginated_response(serializer.data)


class RecommendationRefreshView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Recommendations"])
    def post(self, request):
        from apps.jobs.tasks import refresh_recommendations

        refresh_recommendations.delay(str(request.user.public_id))
        snapshot, _ = RecommendationSnapshot.objects.get_or_create(user=request.user)
        snapshot.refreshed_at = timezone.now()
        snapshot.save(update_fields=["refreshed_at", "updated_at"])
        return accepted_response(
            data={"refreshed_at": snapshot.refreshed_at},
            message="Recommendation refresh queued.",
        )
