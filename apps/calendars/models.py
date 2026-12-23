from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class CalendarConnection(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="calendar_connections",
    )
    provider = models.CharField(max_length=20)
    account_email = models.EmailField(blank=True)
    status = models.CharField(max_length=20, default="pending")
    oauth_state = models.CharField(max_length=64, blank=True, db_index=True)
    redirect_uri = models.URLField(blank=True, max_length=500)
    access_token = models.TextField(blank=True)
    refresh_token = models.TextField(blank=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "calendar_connections"
        unique_together = ("user", "provider")


class CalendarEvent(TimeStampedModel, PublicIdModel):
    connection = models.ForeignKey(
        CalendarConnection, on_delete=models.CASCADE, related_name="events"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="calendar_events"
    )
    title = models.CharField(max_length=255)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField(null=True, blank=True)
    location = models.CharField(max_length=255, blank=True)
    meeting_url = models.URLField(blank=True)

    class Meta:
        db_table = "calendar_events"
        ordering = ["starts_at"]
