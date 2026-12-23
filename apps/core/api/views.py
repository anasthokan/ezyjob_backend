"""Phase 1 HTTP views: health, readiness, and API version."""

from django.db import connection
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.core.responses import error_response, success_response


class HealthView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes: list = []

    @extend_schema(
        tags=["Health"],
        auth=[],
        responses={
            200: OpenApiResponse(description="Process is alive."),
        },
    )
    def get(self, request):  # noqa: ARG002
        return Response({"success": True, "status": "healthy"})


class HealthReadyView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    @extend_schema(
        tags=["Health"],
        auth=[],
        responses={
            200: OpenApiResponse(description="Application can serve traffic."),
            503: OpenApiResponse(description="A required dependency is unavailable."),
        },
    )
    def get(self, request):  # noqa: ARG002
        try:
            connection.ensure_connection()
        except Exception:
            return error_response(
                message="Service is not ready.",
                errors=[
                    {
                        "field": None,
                        "code": "not_ready",
                        "detail": "A required dependency is unavailable.",
                    }
                ],
                http_status=503,
            )
        return Response({"success": True, "status": "ready"})


class ApiVersionView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    @extend_schema(
        tags=["Meta"],
        auth=[],
        responses={200: OpenApiResponse(description="API version metadata.")},
    )
    def get(self, request):  # noqa: ARG002
        return success_response(
            data={"version": "v1", "service_name": "ezyjob"},
            message="EzyJob API v1.",
        )
