from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class JobSearchStatus(models.TextChoices):
    ACTIVELY_LOOKING = "ACTIVELY_LOOKING", "Actively looking"
    OPEN = "OPEN", "Open to opportunities"
    NOT_LOOKING = "NOT_LOOKING", "Not looking"


class SkillProficiency(models.TextChoices):
    BEGINNER = "BEGINNER", "Beginner"
    INTERMEDIATE = "INTERMEDIATE", "Intermediate"
    ADVANCED = "ADVANCED", "Advanced"
    EXPERT = "EXPERT", "Expert"


class Profile(TimeStampedModel, PublicIdModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    preferred_name = models.CharField(max_length=150, blank=True)
    pronouns = models.CharField(max_length=64, blank=True)
    phone_country_code = models.CharField(max_length=8, blank=True, default="+1")
    phone = models.CharField(max_length=40, blank=True)
    headline = models.CharField(max_length=255, blank=True)
    professional_summary = models.TextField(blank=True)
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    personal_website = models.URLField(blank=True)
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    state = models.CharField(max_length=120, blank=True)
    postal_code = models.CharField(max_length=32, blank=True)
    country_name = models.CharField(max_length=120, blank=True)
    work_authorized = models.CharField(max_length=8, blank=True)
    needs_sponsorship_answer = models.CharField(max_length=8, blank=True)
    willing_to_relocate = models.CharField(max_length=8, blank=True)
    remote_ok = models.CharField(max_length=8, blank=True)
    over_18 = models.CharField(max_length=8, blank=True)
    desired_salary = models.CharField(max_length=64, blank=True)
    notice_period = models.CharField(max_length=120, blank=True)
    how_heard = models.CharField(max_length=255, blank=True)
    gender = models.CharField(max_length=32, blank=True)
    race_ethnicity = models.CharField(max_length=80, blank=True)
    veteran_status = models.CharField(max_length=32, blank=True)
    disability_status = models.CharField(max_length=32, blank=True)
    work_auth_type = models.CharField(max_length=120, blank=True)
    work_auth_validity = models.CharField(max_length=64, blank=True)
    cover_letter = models.TextField(blank=True)
    accepted_terms = models.BooleanField(default=False)
    registration_completed_at = models.DateTimeField(null=True, blank=True)
    job_search_status = models.CharField(
        max_length=32,
        choices=JobSearchStatus.choices,
        default=JobSearchStatus.OPEN,
    )
    work_authorization = models.ForeignKey(
        "lookups.WorkAuthorization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="profiles",
    )
    recruiter_visible = models.BooleanField(default=False)
    country = models.ForeignKey(
        "lookups.Country",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="profiles",
    )
    region = models.ForeignKey(
        "lookups.Region",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="profiles",
    )
    city = models.CharField(max_length=120, blank=True)
    avatar = models.FileField(upload_to="avatars/", blank=True, null=True)
    avatar_preset = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = "profiles"


class ProfilePreferences(TimeStampedModel, PublicIdModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="preferences",
    )
    minimum_salary = models.PositiveIntegerField(null=True, blank=True)
    target_salary = models.PositiveIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    target_experience_level = models.ForeignKey(
        "lookups.ExperienceLevel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="preference_users",
    )
    needs_sponsorship = models.BooleanField(default=False)
    weekly_application_target = models.PositiveIntegerField(default=0)
    daily_job_alerts = models.BooleanField(default=True)
    work_models = models.ManyToManyField(
        "lookups.WorkModel", blank=True, related_name="preference_users"
    )
    preferred_locations = models.ManyToManyField(
        "lookups.Region", blank=True, related_name="preference_users"
    )

    class Meta:
        db_table = "profile_preferences"


class Experience(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="experiences"
    )
    title = models.CharField(max_length=255)
    company_name = models.CharField(max_length=255)
    location = models.CharField(max_length=255, blank=True)
    work_model = models.ForeignKey(
        "lookups.WorkModel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="experiences",
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    start_label = models.CharField(max_length=64, blank=True)
    end_label = models.CharField(max_length=64, blank=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "experiences"
        ordering = ["-is_current", "-start_date", "-created_at"]


class Education(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="educations"
    )
    school = models.CharField(max_length=255)
    degree = models.CharField(max_length=255, blank=True)
    field_of_study = models.CharField(max_length=255, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    graduation_year = models.CharField(max_length=16, blank=True)
    grade = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = "educations"
        ordering = ["-end_date", "-created_at"]


class ProfileSkill(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile_skills"
    )
    skill = models.ForeignKey(
        "lookups.Skill", on_delete=models.CASCADE, related_name="profile_skills"
    )
    proficiency = models.CharField(
        max_length=20,
        choices=SkillProficiency.choices,
        default=SkillProficiency.INTERMEDIATE,
    )

    class Meta:
        db_table = "profile_skills"
        unique_together = ("user", "skill")
        ordering = ["skill__name"]


class Certification(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="certifications",
    )
    name = models.CharField(max_length=255)
    issuer = models.CharField(max_length=255, blank=True)
    credential_id = models.CharField(max_length=255, blank=True)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    credential_url = models.URLField(blank=True)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "certifications"
        ordering = ["-issue_date", "-created_at"]


class Onboarding(TimeStampedModel, PublicIdModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="onboarding"
    )
    years_of_experience = models.PositiveIntegerField(null=True, blank=True)
    work_authorization = models.ForeignKey(
        "lookups.WorkAuthorization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="onboardings",
    )
    country = models.ForeignKey(
        "lookups.Country",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="onboardings",
    )
    needs_sponsorship = models.BooleanField(default=False)
    minimum_salary = models.PositiveIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    weekly_application_target = models.PositiveIntegerField(null=True, blank=True)
    career_goals_completed = models.BooleanField(default=False)
    job_preferences_completed = models.BooleanField(default=False)
    resume_uploaded = models.BooleanField(default=False)
    application_target_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    target_roles = models.ManyToManyField(
        "lookups.TargetRole", blank=True, related_name="onboardings"
    )
    target_role_names = models.JSONField(default=list, blank=True)
    regions = models.ManyToManyField(
        "lookups.Region", blank=True, related_name="onboardings"
    )
    work_models = models.ManyToManyField(
        "lookups.WorkModel", blank=True, related_name="onboardings"
    )
    job_types = models.ManyToManyField(
        "lookups.JobType", blank=True, related_name="onboardings"
    )

    class Meta:
        db_table = "onboardings"

    @property
    def is_complete(self) -> bool:
        return self.completed_at is not None
