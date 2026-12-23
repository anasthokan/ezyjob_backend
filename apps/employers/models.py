from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class WorkMode(models.TextChoices):
    REMOTE = "remote", "Remote"
    HYBRID = "hybrid", "Hybrid"
    ONSITE = "onsite", "Onsite"


class EmployerJobStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PENDING_APPROVAL = "pending_approval", "Pending approval"
    ACTIVE = "active", "Active"
    PAUSED = "paused", "Paused"
    CLOSED = "closed", "Closed"
    EXPIRED = "expired", "Expired"
    REJECTED = "rejected", "Rejected"


class EmployerVerificationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    VERIFIED = "verified", "Verified"


class EmployerAccountStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    ACTIVE = "active", "Active"
    SUSPENDED = "suspended", "Suspended"


class EmployerTier(models.TextChoices):
    STARTER = "starter", "Starter"
    BUSINESS = "business", "Business"
    ENTERPRISE = "enterprise", "Enterprise"


class ApplicantStatus(models.TextChoices):
    APPLIED = "applied", "Applied"
    SCREENING = "screening", "Screening"
    INTERVIEWING = "interviewing", "Interviewing"
    OFFER = "offer", "Offer"
    REJECTED = "rejected", "Rejected"
    WITHDRAWN = "withdrawn", "Withdrawn"
    SHORTLISTED = "shortlisted", "Shortlisted"


class EmployerProfile(TimeStampedModel, PublicIdModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="employer_profile",
    )
    phone = models.CharField(max_length=40, blank=True)
    title = models.CharField(max_length=255, blank=True)
    linkedin_url = models.URLField(blank=True)

    class Meta:
        db_table = "employer_profiles"


class CompanyProfile(TimeStampedModel, PublicIdModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_profile",
    )
    name = models.CharField(max_length=255, blank=True)
    domain = models.CharField(max_length=255, blank=True, db_index=True)
    website = models.URLField(blank=True)
    industry = models.CharField(max_length=120, blank=True)
    company_size = models.CharField(max_length=64, blank=True)
    location = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    logo = models.FileField(upload_to="company_logos/", blank=True, null=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=40, blank=True)
    linkedin_url = models.URLField(blank=True)
    accepted_work_authorizations = models.JSONField(default=list, blank=True)
    accepted_terms = models.BooleanField(default=False)
    verification_status = models.CharField(
        max_length=20,
        choices=EmployerVerificationStatus.choices,
        default=EmployerVerificationStatus.PENDING,
        db_index=True,
    )
    account_status = models.CharField(
        max_length=20,
        choices=EmployerAccountStatus.choices,
        default=EmployerAccountStatus.PENDING,
        db_index=True,
    )
    tier = models.CharField(
        max_length=20,
        choices=EmployerTier.choices,
        default=EmployerTier.STARTER,
        db_index=True,
    )
    founded_year = models.PositiveIntegerField(null=True, blank=True)
    ats_name = models.CharField(max_length=120, blank=True)
    seats = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "company_profiles"


class JobApplicant(TimeStampedModel, PublicIdModel):
    job = models.ForeignKey(
        "jobs.Job",
        on_delete=models.CASCADE,
        related_name="applicants",
    )
    candidate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="employer_job_applications",
    )
    resume = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employer_applications",
    )
    cover_letter = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=ApplicantStatus.choices,
        default=ApplicantStatus.APPLIED,
        db_index=True,
    )
    ats_score = models.PositiveIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)
    shortlisted = models.BooleanField(default=False)

    class Meta:
        db_table = "employer_job_applicants"
        unique_together = ("job", "candidate")
        ordering = ["-created_at"]
