from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import PublicIdModel, TimeStampedModel
from apps.jobs.constants import EZYJOB_PORTAL_PLATFORM

WORK_MODE_CHOICES = (
    ("remote", "Remote"),
    ("hybrid", "Hybrid"),
    ("onsite", "Onsite"),
)

EMPLOYER_JOB_STATUS_CHOICES = (
    ("draft", "Draft"),
    ("pending_approval", "Pending approval"),
    ("active", "Active"),
    ("paused", "Paused"),
    ("closed", "Closed"),
    ("expired", "Expired"),
    ("rejected", "Rejected"),
)


class Company(TimeStampedModel, PublicIdModel):
    name = models.CharField(max_length=255)
    normalized_name = models.CharField(max_length=255, db_index=True)
    website = models.URLField(blank=True)
    h1b_sponsor = models.BooleanField(default=False)
    sponsorship_notes = models.TextField(blank=True)
    logo_url = models.URLField(blank=True)

    class Meta:
        db_table = "companies"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.normalized_name = (self.name or "").strip().lower()
        super().save(*args, **kwargs)


class Job(TimeStampedModel, PublicIdModel):
    """Job posting aligned with jobs.csv ingest schema + employer portal fields."""

    # CSV: id
    source_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="External job id from the source platform (CSV `id`).",
    )
    # CSV: title
    title = models.CharField(max_length=512)
    # CSV: company (string); optional linked Company row
    company = models.CharField(max_length=255, db_index=True, null=True, blank=True)
    company_ref = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
    )
    # CSV: skills (JSON list)
    skills = models.JSONField(default=list, blank=True)
    # CSV: state
    state = models.CharField(max_length=255, blank=True, db_index=True)
    # CSV: location
    location = models.CharField(max_length=512, blank=True)
    # CSV: platform
    platform = models.CharField(max_length=120, blank=True, db_index=True)
    # CSV: days_ago
    days_ago = models.PositiveIntegerField(null=True, blank=True)
    # CSV: url
    url = models.URLField(max_length=1000, blank=True)
    # CSV: posted_at
    posted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    # CSV: first_seen_at / last_seen_at
    first_seen_at = models.DateTimeField(null=True, blank=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    # CSV: e_verified / e_verify_name
    e_verified = models.CharField(max_length=64, blank=True, default="unknown")
    e_verify_name = models.CharField(max_length=255, blank=True)

    description = models.TextField(blank=True)
    raw_description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    # Employer portal fields (nullable so ingest/extension jobs stay unchanged)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="employer_job_posts",
    )
    employer_company = models.ForeignKey(
        "employers.CompanyProfile",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="job_posts",
    )
    country = models.ForeignKey(
        "lookups.Country",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="portal_jobs",
    )
    region = models.ForeignKey(
        "lookups.Region",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="portal_jobs",
    )
    work_mode = models.CharField(
        max_length=16,
        choices=WORK_MODE_CHOICES,
        blank=True,
        default="",
    )
    employment_type = models.CharField(max_length=64, blank=True)
    experience_level = models.CharField(max_length=64, blank=True)
    salary_min = models.PositiveIntegerField(null=True, blank=True)
    salary_max = models.PositiveIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=3, blank=True, default="")
    h1b_available = models.BooleanField(default=False)
    requires_clearance = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=EMPLOYER_JOB_STATUS_CHOICES,
        blank=True,
        default="",
        db_index=True,
    )
    department = models.CharField(max_length=120, blank=True)
    rejection_reason = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_employer_jobs",
    )
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "jobs"
        ordering = ["-posted_at", "-created_at"]
        indexes = [
            models.Index(fields=["platform", "source_id"], name="jobs_platfor_e05fb8_idx"),
            models.Index(fields=["company", "title"], name="jobs_company_52314f_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.title} @ {self.company}"

    @property
    def source_url(self) -> str:
        return self.url

    @property
    def application_url(self) -> str:
        return self.url

    @property
    def source_code(self) -> str:
        return self.platform

    @property
    def external_job_id(self) -> str:
        return self.source_id

    @property
    def display_company_name(self) -> str:
        if self.company_ref_id:
            return self.company_ref.name
        if self.employer_company_id:
            return self.employer_company.name
        return self.company

    @property
    def e_verify(self) -> bool:
        return (self.e_verified or "").strip().lower() in {"yes", "true", "1"}

    @e_verify.setter
    def e_verify(self, value: bool) -> None:
        self.e_verified = "yes" if value else "no"

    @property
    def is_portal_job(self) -> bool:
        return self.platform == EZYJOB_PORTAL_PLATFORM

    def sync_portal_visibility(self) -> None:
        """Portal jobs are candidate-visible only when admin-approved (status=active)."""
        if self.is_portal_job:
            self.is_active = self.status == "active"

    def save(self, *args, **kwargs):
        if self.company_ref_id and not self.company:
            self.company = self.company_ref.name
        if self.employer_company_id and not self.company:
            self.company = self.employer_company.name
        if self.is_portal_job:
            self.sync_portal_visibility()
            update_fields = kwargs.get("update_fields")
            if update_fields is not None:
                kwargs["update_fields"] = list(set(update_fields) | {"is_active", "status"})
        elif self.posted_at is None:
            self.posted_at = timezone.now()
        if self.first_seen_at is None:
            self.first_seen_at = timezone.now()
        if self.last_seen_at is None:
            self.last_seen_at = timezone.now()
        super().save(*args, **kwargs)


class JobBookmark(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="job_bookmarks"
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="bookmarks")

    class Meta:
        db_table = "job_bookmarks"
        unique_together = ("user", "job")


class JobView(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="job_views"
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="views")

    class Meta:
        db_table = "job_views"


class SavedSearch(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_searches"
    )
    name = models.CharField(max_length=255)
    keywords = models.CharField(max_length=255, blank=True)
    filters = models.JSONField(default=dict, blank=True)
    alerts_enabled = models.BooleanField(default=False)
    alert_frequency = models.CharField(max_length=20, default="DAILY")

    class Meta:
        db_table = "saved_searches"
        ordering = ["-created_at"]


class RecommendationSnapshot(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recommendation_snapshot",
    )
    job_ids = models.JSONField(default=list, blank=True)
    refreshed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "recommendation_snapshots"
