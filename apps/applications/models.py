from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, SoftDeleteModel, TimeStampedModel


class ApplicationStatus(models.TextChoices):
    SAVED = "SAVED", "Saved"
    APPLIED = "APPLIED", "Applied"
    INTERVIEWING = "INTERVIEWING", "Interviewing"
    OFFER = "OFFER", "Offer"
    REJECTED = "REJECTED", "Rejected"
    WITHDRAWN = "WITHDRAWN", "Withdrawn"
    ACCEPTED = "ACCEPTED", "Accepted"


class ContactType(models.TextChoices):
    RECRUITER = "RECRUITER", "Recruiter"
    HIRING_MANAGER = "HIRING_MANAGER", "Hiring manager"
    REFERRAL = "REFERRAL", "Referral"
    OTHER = "OTHER", "Other"


class InterviewType(models.TextChoices):
    PHONE_SCREEN = "PHONE_SCREEN", "Phone screen"
    VIDEO = "VIDEO", "Video"
    ONSITE = "ONSITE", "On-site"
    TECHNICAL = "TECHNICAL", "Technical"
    BEHAVIORAL = "BEHAVIORAL", "Behavioral"
    OTHER = "OTHER", "Other"


class InterviewStatus(models.TextChoices):
    SCHEDULED = "SCHEDULED", "Scheduled"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"
    RESCHEDULED = "RESCHEDULED", "Rescheduled"


class Application(TimeStampedModel, PublicIdModel, SoftDeleteModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications"
    )
    job = models.ForeignKey(
        "jobs.Job", on_delete=models.SET_NULL, null=True, blank=True, related_name="applications"
    )
    role = models.CharField(max_length=255)
    company_name = models.CharField(max_length=255)
    url = models.URLField(blank=True, max_length=500)
    job_type = models.ForeignKey(
        "lookups.JobType", on_delete=models.SET_NULL, null=True, blank=True
    )
    work_model = models.ForeignKey(
        "lookups.WorkModel", on_delete=models.SET_NULL, null=True, blank=True
    )
    location = models.CharField(max_length=255, blank=True)
    compensation = models.CharField(max_length=255, blank=True)
    job_type_label = models.CharField(max_length=64, blank=True)
    resume_used = models.CharField(max_length=255, blank=True)
    contact_info = models.CharField(max_length=255, blank=True)
    status_code = models.CharField(
        max_length=20, choices=ApplicationStatus.choices, default=ApplicationStatus.SAVED
    )
    applied_on = models.DateField(null=True, blank=True)
    follow_up_on = models.DateField(null=True, blank=True)
    deadline_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    resume = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications",
    )

    class Meta:
        db_table = "applications"
        ordering = ["-created_at"]


class ApplicationStatusHistory(TimeStampedModel, PublicIdModel):
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="status_history"
    )
    from_status = models.CharField(max_length=20, blank=True)
    to_status = models.CharField(max_length=20)
    note = models.TextField(blank=True)

    class Meta:
        db_table = "application_status_history"
        ordering = ["-created_at"]


class ApplicationNote(TimeStampedModel, PublicIdModel):
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="note_items"
    )
    body = models.TextField()

    class Meta:
        db_table = "application_notes"
        ordering = ["-created_at"]


class ApplicationContact(TimeStampedModel, PublicIdModel):
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="contacts"
    )
    type = models.CharField(max_length=20, choices=ContactType.choices, default=ContactType.OTHER)
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    company = models.CharField(max_length=255, blank=True)
    linkedin_url = models.URLField(blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "application_contacts"
        ordering = ["name"]


class Interview(TimeStampedModel, PublicIdModel):
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="interviews"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="interviews"
    )
    round_number = models.PositiveIntegerField(default=1)
    round_name = models.CharField(max_length=255, blank=True)
    type = models.CharField(
        max_length=20, choices=InterviewType.choices, default=InterviewType.OTHER
    )
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    timezone = models.CharField(max_length=64, blank=True)
    meeting_url = models.URLField(blank=True)
    interviewer_name = models.CharField(max_length=255, blank=True)
    status = models.CharField(
        max_length=20, choices=InterviewStatus.choices, default=InterviewStatus.SCHEDULED
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "interviews"
        ordering = ["starts_at"]


class ApplicationDocument(TimeStampedModel, PublicIdModel):
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="attached_documents"
    )
    document = models.ForeignKey(
        "documents.Document", on_delete=models.CASCADE, related_name="application_links"
    )
    usage_type = models.CharField(max_length=40, default="RESUME")

    class Meta:
        db_table = "application_documents"
        unique_together = ("application", "document", "usage_type")
