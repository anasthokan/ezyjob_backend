from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class ExtensionInstallation(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="extension_installations",
    )
    extension_version = models.CharField(max_length=40, blank=True)
    browser = models.CharField(max_length=80, blank=True)
    os = models.CharField(max_length=80, blank=True)
    last_heartbeat_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "extension_installations"


class AutofillEvent(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="autofill_events"
    )
    source_code = models.CharField(max_length=40, blank=True)
    source_url = models.URLField(blank=True, max_length=500)
    fields_filled = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "autofill_events"
        ordering = ["-created_at"]
