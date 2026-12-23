from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.core.responses import created_response, success_response
from apps.core.throttles import ExtensionIngestThrottle
from apps.extension.models import AutofillEvent, ExtensionInstallation
from apps.jobs.models import Company, Job
from apps.jobs.serializers import JobSerializer
from apps.profiles.serializers import ProfileSerializer
from apps.profiles.views import _profile


class RegisterSerializer(serializers.Serializer):
    extension_version = serializers.CharField(required=False, allow_blank=True)
    browser = serializers.CharField(required=False, allow_blank=True)
    os = serializers.CharField(required=False, allow_blank=True)


class HeartbeatSerializer(serializers.Serializer):
    extension_version = serializers.CharField(required=False, allow_blank=True)


class JobClipSerializer(serializers.Serializer):
    source_code = serializers.CharField(required=False, allow_blank=True)
    external_job_id = serializers.CharField(required=False, allow_blank=True)
    source_url = serializers.URLField(required=False, allow_blank=True)
    application_url = serializers.URLField(required=False, allow_blank=True)
    title = serializers.CharField()
    company_name = serializers.CharField()
    location = serializers.CharField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    work_model = serializers.CharField(required=False, allow_blank=True)
    job_type = serializers.CharField(required=False, allow_blank=True)
    h1b_available = serializers.BooleanField(required=False, default=False)


class BulkClipSerializer(serializers.Serializer):
    jobs = JobClipSerializer(many=True)


class DuplicateCheckSerializer(JobClipSerializer):
    title = serializers.CharField(required=False, allow_blank=True)
    company_name = serializers.CharField(required=False, allow_blank=True)


class AutofillEventSerializer(serializers.Serializer):
    source_code = serializers.CharField(required=False, allow_blank=True)
    source_url = serializers.URLField(required=False, allow_blank=True)
    fields_filled = serializers.ListField(child=serializers.CharField(), required=False)


def _clip_job(user, payload: dict) -> Job:
    company_name = (payload.get("company_name") or "").strip() or "Unknown"
    company, _ = Company.objects.get_or_create(
        normalized_name=company_name.lower(),
        defaults={"name": company_name},
    )
    source_id = (payload.get("external_job_id") or "").strip()
    platform = (payload.get("source_code") or "extension").strip() or "extension"
    url = payload.get("application_url") or payload.get("source_url") or ""
    if source_id:
        existing = Job.objects.filter(source_id=source_id).first()
        if existing:
            return existing
    if url:
        existing = Job.objects.filter(url=url).first()
        if existing:
            return existing
    if not source_id:
        source_id = f"extension-{timezone.now().timestamp()}-{user.pk}"
    job = Job.objects.create(
        source_id=source_id,
        title=payload["title"],
        company_name=company_name,
        company=company,
        location=payload.get("location") or "",
        state=payload.get("location") or "",
        platform=platform,
        url=url,
        description=payload.get("description") or "",
        e_verified="yes" if payload.get("h1b_available") else "unknown",
        is_active=True,
    )
    return job


class RegisterView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Extension"], request=RegisterSerializer)
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        installation, _ = ExtensionInstallation.objects.update_or_create(
            user=request.user,
            defaults={
                **serializer.validated_data,
                "last_heartbeat_at": timezone.now(),
            },
        )
        return created_response(
            data={"public_id": str(installation.public_id)},
            message="Extension registered.",
        )


class HeartbeatView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Extension"], request=HeartbeatSerializer)
    def post(self, request):
        serializer = HeartbeatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        installation, _ = ExtensionInstallation.objects.get_or_create(user=request.user)
        if serializer.validated_data.get("extension_version"):
            installation.extension_version = serializer.validated_data["extension_version"]
        installation.last_heartbeat_at = timezone.now()
        installation.save()
        return success_response(
            data={"last_heartbeat_at": installation.last_heartbeat_at},
            message="Heartbeat recorded.",
        )


class ExtensionProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Extension"])
    def get(self, request):
        profile = _profile(request.user)
        return success_response(
            data=ProfileSerializer(profile, context={"request": request}).data,
            message="Extension profile retrieved.",
        )


class DuplicateCheckView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ExtensionIngestThrottle]

    @extend_schema(tags=["Extension"], request=DuplicateCheckSerializer)
    def post(self, request):
        serializer = DuplicateCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        job = None
        if data.get("external_job_id"):
            job = Job.objects.filter(source_id=data["external_job_id"]).first()
        if job is None and data.get("source_url"):
            job = Job.objects.filter(url=data["source_url"]).first()
        if job is None and data.get("application_url"):
            job = Job.objects.filter(url=data["application_url"]).first()
        return success_response(
            data={
                "duplicate": job is not None,
                "job_id": str(job.public_id) if job else None,
            },
            message="Duplicate check completed.",
        )


class ClipJobView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ExtensionIngestThrottle]

    @extend_schema(tags=["Extension"], request=JobClipSerializer)
    def post(self, request):
        serializer = JobClipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = _clip_job(request.user, serializer.validated_data)
        from apps.jobs.models import JobBookmark

        JobBookmark.objects.get_or_create(user=request.user, job=job)
        return created_response(data=JobSerializer(job).data, message="Job clipped.")


class BulkClipView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ExtensionIngestThrottle]

    @extend_schema(tags=["Extension"], request=BulkClipSerializer)
    def post(self, request):
        serializer = BulkClipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from apps.jobs.models import JobBookmark

        jobs = []
        for item in serializer.validated_data["jobs"]:
            job = _clip_job(request.user, item)
            JobBookmark.objects.get_or_create(user=request.user, job=job)
            jobs.append(job)
        return created_response(
            data=JobSerializer(jobs, many=True).data, message="Jobs clipped."
        )


class AutofillEventView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ExtensionIngestThrottle]

    @extend_schema(tags=["Extension"], request=AutofillEventSerializer)
    def post(self, request):
        serializer = AutofillEventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = AutofillEvent.objects.create(user=request.user, **serializer.validated_data)
        return created_response(
            data={"public_id": str(event.public_id)}, message="Autofill event recorded."
        )
