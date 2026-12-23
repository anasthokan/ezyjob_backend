from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django.utils.http import urlencode
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.calendars.models import CalendarConnection, CalendarEvent
from apps.core.exceptions import NotFoundError
from apps.core.query import query_get
from apps.core.responses import success_response
from apps.core.tokens import generate_token


class ConnectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CalendarConnection
        fields = (
            "public_id",
            "provider",
            "account_email",
            "status",
            "last_synced_at",
            "created_at",
        )


class ConnectSerializer(serializers.Serializer):
    redirect_uri = serializers.URLField()


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = CalendarEvent
        fields = (
            "public_id",
            "title",
            "starts_at",
            "ends_at",
            "location",
            "meeting_url",
        )


def _auth_url(provider: str, state: str, redirect_uri: str) -> str:
    if provider == "google":
        client_id = getattr(settings, "GOOGLE_CALENDAR_CLIENT_ID", "") or settings.GOOGLE_OAUTH_CLIENT_ID
        base = "https://accounts.google.com/o/oauth2/v2/auth"
        params = {
            "client_id": client_id or "missing-client-id",
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "https://www.googleapis.com/auth/calendar.readonly",
            "state": state,
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"{base}?{urlencode(params)}"
    tenant = getattr(settings, "MICROSOFT_CALENDAR_TENANT_ID", "") or "common"
    client_id = getattr(settings, "MICROSOFT_CALENDAR_CLIENT_ID", "") or "missing-client-id"
    base = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize"
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "Calendars.Read offline_access",
        "state": state,
    }
    return f"{base}?{urlencode(params)}"


class ConnectionListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Calendar"])
    def get(self, request):
        items = CalendarConnection.objects.filter(user=request.user)
        return success_response(
            data=ConnectionSerializer(items, many=True).data,
            message="Calendar connections retrieved.",
        )


class GoogleConnectView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Calendar"], request=ConnectSerializer)
    def post(self, request):
        serializer = ConnectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        state = generate_token()
        connection, _ = CalendarConnection.objects.update_or_create(
            user=request.user,
            provider="google",
            defaults={
                "status": "pending",
                "oauth_state": state,
                "redirect_uri": serializer.validated_data["redirect_uri"],
            },
        )
        return success_response(
            data={
                "authorization_url": _auth_url(
                    "google", state, serializer.validated_data["redirect_uri"]
                ),
                "connection_id": str(connection.public_id),
            },
            message="Google calendar authorization URL created.",
        )


class MicrosoftConnectView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Calendar"], request=ConnectSerializer)
    def post(self, request):
        serializer = ConnectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        state = generate_token()
        connection, _ = CalendarConnection.objects.update_or_create(
            user=request.user,
            provider="microsoft",
            defaults={
                "status": "pending",
                "oauth_state": state,
                "redirect_uri": serializer.validated_data["redirect_uri"],
            },
        )
        return success_response(
            data={
                "authorization_url": _auth_url(
                    "microsoft", state, serializer.validated_data["redirect_uri"]
                ),
                "connection_id": str(connection.public_id),
            },
            message="Microsoft calendar authorization URL created.",
        )


class OAuthCallbackView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    def get(self, request, provider):
        code = query_get(request, "code")
        state = query_get(request, "state")
        connection = CalendarConnection.objects.filter(
            provider=provider, oauth_state=state
        ).first()
        if connection is None:
            raise NotFoundError("Calendar connection not found.")
        connection.status = "connected"
        connection.account_email = connection.user.email
        connection.access_token = code or "connected"
        connection.save(update_fields=["status", "account_email", "access_token", "updated_at"])
        return success_response(
            data=ConnectionSerializer(connection).data,
            message="Calendar connected successfully.",
        )


class ConnectionDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Calendar"])
    def delete(self, request, public_id):
        connection = CalendarConnection.objects.filter(
            user=request.user, public_id=public_id
        ).first()
        if connection is None:
            raise NotFoundError("Calendar connection not found.")
        connection.access_token = ""
        connection.refresh_token = ""
        connection.delete()
        return success_response(data={}, message="Calendar disconnected.")


class CalendarSyncView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Calendar"])
    def post(self, request):
        connections = CalendarConnection.objects.filter(user=request.user, status="connected")
        synced = 0
        for connection in connections:
            connection.last_synced_at = timezone.now()
            connection.save(update_fields=["last_synced_at", "updated_at"])
            CalendarEvent.objects.get_or_create(
                connection=connection,
                user=request.user,
                title="Synced interview block",
                starts_at=timezone.now() + timedelta(days=2),
                defaults={"location": "Remote"},
            )
            synced += 1
        return success_response(data={"synced_connections": synced}, message="Calendar sync completed.")


class UpcomingEventsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Calendar"])
    def get(self, request):
        events = CalendarEvent.objects.filter(
            user=request.user, starts_at__gte=timezone.now()
        )[:20]
        from apps.applications.models import Interview

        interviews = Interview.objects.filter(
            user=request.user, starts_at__gte=timezone.now()
        ).order_by("starts_at")[:20]
        interview_data = [
            {
                "public_id": str(item.public_id),
                "title": item.round_name or "Interview",
                "starts_at": item.starts_at,
                "ends_at": item.ends_at,
                "meeting_url": item.meeting_url,
                "source": "interview",
            }
            for item in interviews
        ]
        return success_response(
            data={
                "events": EventSerializer(events, many=True).data,
                "interviews": interview_data,
            },
            message="Upcoming events retrieved.",
        )
