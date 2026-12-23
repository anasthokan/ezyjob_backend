from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, SoftDeleteModel, TimeStampedModel


class Document(TimeStampedModel, PublicIdModel, SoftDeleteModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="documents"
    )
    name = models.CharField(max_length=255)
    document_type = models.CharField(max_length=40, default="resume")
    file = models.FileField(upload_to="documents/%Y/%m/")
    mime_type = models.CharField(max_length=120, blank=True)
    size_bytes = models.PositiveIntegerField(default=0)
    is_default = models.BooleanField(default=False)
    original_filename = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "documents"
        ordering = ["-is_default", "-created_at"]


class DocumentVersion(TimeStampedModel, PublicIdModel):
    document = models.ForeignKey(
        Document, on_delete=models.CASCADE, related_name="versions"
    )
    file = models.FileField(upload_to="documents/versions/%Y/%m/")
    mime_type = models.CharField(max_length=120, blank=True)
    size_bytes = models.PositiveIntegerField(default=0)
    version_number = models.PositiveIntegerField()

    class Meta:
        db_table = "document_versions"
        ordering = ["-version_number"]
        unique_together = ("document", "version_number")


class CoverLetterTemplate(TimeStampedModel, PublicIdModel, SoftDeleteModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cover_letter_templates",
    )
    name = models.CharField(max_length=255)
    body = models.TextField()
    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "cover_letter_templates"
        ordering = ["-is_default", "-created_at"]
