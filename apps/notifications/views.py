from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.core.exceptions import NotFoundError
from apps.core.pagination import StandardPageNumberPagination
from apps.core.responses import created_response, success_response
from apps.notifications.models import Notification, NotificationPreference, Reminder
from apps.notifications.signals import DEFAULT_TYPES


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("public_id", "type", "title", "body", "is_read", "payload", "created_at")


class PreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = ("email_enabled", "push_enabled", "types")


class ReminderSerializer(serializers.ModelSerializer):
    application_id = serializers.UUIDField(required=False, allow_null=True, write_only=True)
    job_id = serializers.UUIDField(required=False, allow_null=True, write_only=True)
    interview_id = serializers.UUIDField(required=False, allow_null=True, write_only=True)

    class Meta:
        model = Reminder
        fields = (
            "public_id",
            "type",
            "title",
            "description",
            "scheduled_at",
            "timezone",
            "delivery_channel",
            "recurrence_rule",
            "completed_at",
            "application_id",
            "job_id",
            "interview_id",
            "created_at",
        )

    def create(self, validated_data):
        from apps.applications.models import Application, Interview
        from apps.jobs.models import Job

        user = validated_data.pop("user")
        application_id = validated_data.pop("application_id", None)
        job_id = validated_data.pop("job_id", None)
        interview_id = validated_data.pop("interview_id", None)
        reminder = Reminder(user=user, **validated_data)
        if application_id:
            reminder.application = Application.objects.filter(
                user=user, public_id=application_id
            ).first()
        if job_id:
            reminder.job = Job.objects.filter(public_id=job_id).first()
        if interview_id:
            reminder.interview = Interview.objects.filter(
                user=user, public_id=interview_id
            ).first()
        reminder.save()
        return reminder


class SnoozeSerializer(serializers.Serializer):
    until = serializers.DateTimeField()


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Notifications"])
    def get(self, request):
        qs = Notification.objects.filter(user=request.user)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(NotificationSerializer(page, many=True).data)


class UnreadCountView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Notifications"])
    def get(self, request):
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return success_response(data={"count": count}, message="Unread count retrieved.")


class ReadAllView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Notifications"])
    def post(self, request):
        updated = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return success_response(data={"updated": updated}, message="All notifications marked read.")


class ClearReadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Notifications"])
    def delete(self, request):
        deleted, _ = Notification.objects.filter(user=request.user, is_read=True).delete()
        return success_response(data={"deleted": deleted}, message="Read notifications cleared.")


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Notifications"])
    def patch(self, request, public_id):
        item = Notification.objects.filter(user=request.user, public_id=public_id).first()
        if item is None:
            raise NotFoundError("Notification not found.")
        item.is_read = True
        item.save(update_fields=["is_read", "updated_at"])
        return success_response(data=NotificationSerializer(item).data, message="Notification read.")


class NotificationDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Notifications"])
    def delete(self, request, public_id):
        item = Notification.objects.filter(user=request.user, public_id=public_id).first()
        if item is None:
            raise NotFoundError("Notification not found.")
        item.delete()
        return success_response(data={}, message="Notification deleted.")


class PreferenceView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, user):
        prefs, _ = NotificationPreference.objects.get_or_create(
            user=user, defaults={"types": DEFAULT_TYPES}
        )
        if not prefs.types:
            prefs.types = DEFAULT_TYPES
            prefs.save(update_fields=["types"])
        return prefs

    @extend_schema(tags=["Notifications"])
    def get(self, request):
        return success_response(
            data=PreferenceSerializer(self._get(request.user)).data,
            message="Notification preferences retrieved.",
        )

    @extend_schema(tags=["Notifications"], request=PreferenceSerializer)
    def patch(self, request):
        serializer = PreferenceSerializer(self._get(request.user), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Notification preferences updated.")


class ReminderListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Reminders"])
    def get(self, request):
        items = Reminder.objects.filter(user=request.user)
        return success_response(
            data=ReminderSerializer(items, many=True).data, message="Reminders retrieved."
        )

    @extend_schema(tags=["Reminders"], request=ReminderSerializer)
    def post(self, request):
        serializer = ReminderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data)


class ReminderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, user, public_id):
        obj = Reminder.objects.filter(user=user, public_id=public_id).first()
        if obj is None:
            raise NotFoundError("Reminder not found.")
        return obj

    @extend_schema(tags=["Reminders"])
    def get(self, request, public_id):
        return success_response(
            data=ReminderSerializer(self._get(request.user, public_id)).data,
            message="Reminder retrieved.",
        )

    @extend_schema(tags=["Reminders"], request=ReminderSerializer)
    def patch(self, request, public_id):
        serializer = ReminderSerializer(
            self._get(request.user, public_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Reminder updated.")

    @extend_schema(tags=["Reminders"])
    def delete(self, request, public_id):
        self._get(request.user, public_id).delete()
        return success_response(data={}, message="Reminder deleted.")


class ReminderCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Reminders"])
    def post(self, request, public_id):
        reminder = Reminder.objects.filter(user=request.user, public_id=public_id).first()
        if reminder is None:
            raise NotFoundError("Reminder not found.")
        reminder.completed_at = timezone.now()
        reminder.save(update_fields=["completed_at", "updated_at"])
        return success_response(data=ReminderSerializer(reminder).data, message="Reminder completed.")


class ReminderSnoozeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Reminders"], request=SnoozeSerializer)
    def post(self, request, public_id):
        serializer = SnoozeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reminder = Reminder.objects.filter(user=request.user, public_id=public_id).first()
        if reminder is None:
            raise NotFoundError("Reminder not found.")
        reminder.scheduled_at = serializer.validated_data["until"]
        reminder.save(update_fields=["scheduled_at", "updated_at"])
        return success_response(data=ReminderSerializer(reminder).data, message="Reminder snoozed.")
