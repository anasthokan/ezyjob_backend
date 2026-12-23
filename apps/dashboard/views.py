from datetime import timedelta

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.applications.models import Application, Interview
from apps.core.responses import created_response, success_response
from apps.dashboard.models import Feedback
from apps.offers.models import Offer
from apps.profiles.views import _prefs, _strength


class FeedbackSerializer(serializers.ModelSerializer):
    type = serializers.CharField(source="feedback_type", required=False, allow_blank=True)

    class Meta:
        model = Feedback
        fields = (
            "public_id",
            "category",
            "type",
            "message",
            "page",
            "page_url",
            "rating",
            "status",
            "metadata",
            "created_at",
        )
        read_only_fields = ("public_id", "status", "created_at")


class DashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Dashboard"])
    def get(self, request):
        user = request.user
        week_ago = timezone.now() - timedelta(days=7)
        applications = Application.objects.filter(user=user)
        interviews = Interview.objects.filter(user=user, starts_at__gte=timezone.now())
        offers = Offer.objects.filter(user=user).exclude(status__in=["REJECTED", "DECLINED"])
        prefs = _prefs(user)
        this_week = applications.filter(created_at__gte=week_ago).count()
        return success_response(
            data={
                "applications": {
                    "total": applications.count(),
                    "this_week": this_week,
                },
                "interviews": {"upcoming": interviews.count()},
                "offers": {"active": offers.count()},
                "profile_strength": _strength(user),
                "weekly_target": {
                    "target": prefs.weekly_application_target,
                    "completed": this_week,
                },
            },
            message="Dashboard summary retrieved.",
        )


class FeedbackView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Dashboard"], request=FeedbackSerializer)
    def post(self, request):
        serializer = FeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data, message="Feedback submitted.")
