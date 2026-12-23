from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class ATSAnalysis(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ats_analyses"
    )
    document = models.ForeignKey(
        "documents.Document", on_delete=models.SET_NULL, null=True, blank=True
    )
    job = models.ForeignKey("jobs.Job", on_delete=models.SET_NULL, null=True, blank=True)
    job_title = models.CharField(max_length=255, blank=True)
    job_description = models.TextField(blank=True)
    status = models.CharField(max_length=20, default="COMPLETED")
    score = models.PositiveIntegerField(default=0)
    matched_keywords = models.JSONField(default=list, blank=True)
    missing_keywords = models.JSONField(default=list, blank=True)
    summary = models.TextField(blank=True)

    class Meta:
        db_table = "ats_analyses"
        ordering = ["-created_at"]


class Conversion(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversions"
    )
    document = models.ForeignKey(
        "documents.Document", on_delete=models.CASCADE, related_name="conversions"
    )
    conversion_type = models.CharField(max_length=40)
    status = models.CharField(max_length=20, default="COMPLETED")
    output_file = models.FileField(upload_to="conversions/%Y/%m/", blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = "conversions"
        ordering = ["-created_at"]
