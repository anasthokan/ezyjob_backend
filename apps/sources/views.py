from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from apps.admin_api.permissions import IsPlatformAdmin
from apps.core.exceptions import NotFoundError
from apps.core.pagination import StandardPageNumberPagination
from apps.core.query import query_get
from apps.core.responses import created_response, success_response
from apps.sources.models import IntegrationType, JobSource, SourceHealth, SourceStatus
from apps.sources.serializers import JobSourceSerializer, JobSourceStatusSerializer


def _get_source(public_id) -> JobSource:
    source = JobSource.objects.filter(public_id=public_id).first()
    if source is None:
        raise NotFoundError("Job source not found.")
    return source


def _filtered_sources(request):
    qs = JobSource.objects.all()
    status_value = (query_get(request, "status") or "").strip().lower()
    if status_value:
        if status_value not in SourceStatus.values:
            raise ValidationError({"status": "Status must be active or inactive."})
        qs = qs.filter(status=status_value)

    integration = (
        (query_get(request, "integration_type", "integrationType") or "")
        .strip()
        .lower()
    )
    if integration:
        if integration not in IntegrationType.values:
            raise ValidationError({"integration_type": "Unknown integration type."})
        qs = qs.filter(integration_type=integration)

    health = (query_get(request, "health_status", "healthStatus") or "").strip().lower()
    if health:
        if health not in SourceHealth.values:
            raise ValidationError(
                {"health_status": "Health must be healthy or degrading."}
            )
        qs = qs.filter(health_status=health)

    search = (query_get(request, "search", "q") or "").strip()
    if search:
        qs = qs.filter(
            Q(name__icontains=search)
            | Q(code__icontains=search)
            | Q(host_label__icontains=search)
        )
    return qs


class JobSourceListCreateView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Job Sources"])
    def get(self, request):
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(
            _filtered_sources(request), request, view=self
        )
        serializer = JobSourceSerializer(page, many=True)
        return paginator.get_paginated_response(
            serializer.data,
            message="Job sources retrieved successfully.",
        )

    @extend_schema(tags=["Job Sources"], request=JobSourceSerializer)
    def post(self, request):
        serializer = JobSourceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        source = serializer.save()
        return created_response(
            data=JobSourceSerializer(source).data,
            message="Job source created successfully.",
        )


class JobSourceDetailView(APIView):
    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Job Sources"])
    def get(self, request, public_id):
        source = _get_source(public_id)
        return success_response(
            data=JobSourceSerializer(source).data,
            message="Job source retrieved successfully.",
        )

    @extend_schema(tags=["Job Sources"], request=JobSourceSerializer)
    def patch(self, request, public_id):
        source = _get_source(public_id)
        serializer = JobSourceSerializer(source, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(
            data=serializer.data,
            message="Job source updated successfully.",
        )

    @extend_schema(tags=["Job Sources"])
    def delete(self, request, public_id):
        source = _get_source(public_id)
        source.delete()
        return success_response(data={}, message="Job source deleted successfully.")


class JobSourceStatusView(APIView):
    """Enable or disable a source. Body: {"status": "active" | "inactive"}."""

    permission_classes = [IsPlatformAdmin]

    @extend_schema(tags=["Job Sources"], request=JobSourceStatusSerializer)
    def post(self, request, public_id):
        source = _get_source(public_id)
        serializer = JobSourceStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        status_value = serializer.validated_data["status"]
        if source.status != status_value:
            source.status = status_value
            source.save(update_fields=["status", "updated_at"])
        message = (
            "Job source activated."
            if status_value == SourceStatus.ACTIVE
            else "Job source deactivated."
        )
        return success_response(
            data=JobSourceSerializer(source).data,
            message=message,
        )
