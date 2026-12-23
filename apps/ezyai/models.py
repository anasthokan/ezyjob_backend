from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel
from apps.ezyai.constants import (
    CATEGORIES,
    DEFAULT_AUTO_ANSWER,
    DEFAULT_CATEGORY,
    DEFAULT_GUIDANCE,
    DEFAULT_LENGTH,
    DEFAULT_MODEL,
    DEFAULT_RESUME_NAME,
    DEFAULT_STYLE,
    DEFAULT_TONE,
    LENGTHS,
    MODELS,
    STYLES,
    TONES,
)


class EzyAISession(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ezyai_sessions",
    )
    client_id = models.CharField(max_length=64, blank=True, null=True, db_index=True)
    category = models.CharField(
        max_length=20,
        choices=[(value, value) for value in CATEGORIES],
        default=DEFAULT_CATEGORY,
        db_index=True,
    )
    job_link = models.URLField(max_length=1000, blank=True)
    company = models.CharField(max_length=255)
    role = models.CharField(max_length=255, blank=True)
    job_desc = models.TextField(blank=True)
    resume_name = models.CharField(max_length=255, default=DEFAULT_RESUME_NAME)
    resume_summary = models.TextField(blank=True)
    resume_file = models.FileField(upload_to="ezyai/resumes/%Y/%m/", blank=True)
    resume_original_filename = models.CharField(max_length=255, blank=True)
    model = models.CharField(
        max_length=40,
        choices=[(value, value) for value in MODELS],
        default=DEFAULT_MODEL,
    )
    auto_answer = models.BooleanField(default=DEFAULT_AUTO_ANSWER)
    guidance = models.TextField(blank=True, default=DEFAULT_GUIDANCE)
    style = models.CharField(
        max_length=20,
        choices=[(value, value) for value in STYLES],
        default=DEFAULT_STYLE,
    )
    tone = models.CharField(
        max_length=20,
        choices=[(value, value) for value in TONES],
        default=DEFAULT_TONE,
    )
    length = models.CharField(
        max_length=20,
        choices=[(value, value) for value in LENGTHS],
        default=DEFAULT_LENGTH,
    )
    last_question = models.TextField(blank=True)
    last_answer = models.TextField(blank=True)
    transcript = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "ezyai_sessions"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "client_id"],
                name="ezyai_session_user_client_id_uniq",
            )
        ]
        indexes = [
            models.Index(fields=["user", "-created_at"], name="ezyai_sess_user_created_idx"),
            models.Index(fields=["user", "category"], name="ezyai_sess_user_cat_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.company} ({self.public_id})"


class EzyAIPreference(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ezyai_preferences",
    )
    model = models.CharField(
        max_length=40,
        choices=[(value, value) for value in MODELS],
        default=DEFAULT_MODEL,
    )
    auto_answer = models.BooleanField(default=DEFAULT_AUTO_ANSWER)
    guidance = models.TextField(blank=True, default=DEFAULT_GUIDANCE)
    style = models.CharField(
        max_length=20,
        choices=[(value, value) for value in STYLES],
        default=DEFAULT_STYLE,
    )
    tone = models.CharField(
        max_length=20,
        choices=[(value, value) for value in TONES],
        default=DEFAULT_TONE,
    )
    length = models.CharField(
        max_length=20,
        choices=[(value, value) for value in LENGTHS],
        default=DEFAULT_LENGTH,
    )
    active_session = models.ForeignKey(
        EzyAISession,
        on_delete=models.SET_NULL,
        related_name="active_for_preferences",
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "ezyai_preferences"

    def __str__(self) -> str:
        return f"EzyAI preferences for {self.user_id}"
