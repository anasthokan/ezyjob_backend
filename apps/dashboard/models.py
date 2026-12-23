from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class FeedbackStatus(models.TextChoices):
    NEW = "new", "New"
    IN_REVIEW = "in_review", "In Review"
    RESOLVED = "resolved", "Resolved"


class Feedback(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="feedback",
    )
    category = models.CharField(max_length=40)
    feedback_type = models.CharField(max_length=40, blank=True)
    message = models.TextField()
    page = models.CharField(max_length=255, blank=True)
    page_url = models.URLField(blank=True, max_length=500)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=FeedbackStatus.choices,
        default=FeedbackStatus.NEW,
        db_index=True,
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "feedback"
        ordering = ["-created_at"]
