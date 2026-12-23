"""Custom user. Login identifier is a normalized unique email."""

import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from apps.accounts.managers import UserManager
from apps.core.models import TimeStampedModel, PublicIdModel


class UserRole(models.TextChoices):
    CANDIDATE = "CANDIDATE", "Candidate"
    EMPLOYER = "EMPLOYER", "Employer"
    ADMIN = "ADMIN", "Admin"


class AccountModerationStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    FLAGGED = "flagged", "Flagged"
    SUSPENDED = "suspended", "Suspended"


class User(AbstractBaseUser, PermissionsMixin):
    public_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_index=True,
    )
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)
    email_verified_at = models.DateTimeField(blank=True, null=True)
    google_subject = models.CharField(
        max_length=255, blank=True, null=True, unique=True
    )
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.CANDIDATE,
        db_index=True,
    )
    moderation_status = models.CharField(
        max_length=20,
        choices=AccountModerationStatus.choices,
        default=AccountModerationStatus.ACTIVE,
        db_index=True,
    )
    admin_notes = models.TextField(blank=True)
    admin_role_label = models.CharField(max_length=120, blank=True)
    last_active_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        db_table = "users"
        indexes = [
            models.Index(fields=["is_active"], name="users_is_acti_847b48_idx"),
            models.Index(
                fields=["email_verified_at"], name="users_email_v_00f951_idx"
            ),
        ]

    def __str__(self) -> str:
        return self.email

    @property
    def email_verified(self) -> bool:
        return self.email_verified_at is not None

    def save(self, *args, **kwargs):
        if self.email:
            self.email = UserManager.normalize_email(self.email).strip().lower()
        super().save(*args, **kwargs)


class EmailVerificationToken(TimeStampedModel):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="email_verification_tokens",
    )
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    consumed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "email_verification_tokens"

    @property
    def is_valid(self) -> bool:
        return self.consumed_at is None and self.expires_at >= timezone.now()


class SignupEmailCode(TimeStampedModel):
    """Six-digit code sent before an account exists."""

    email = models.EmailField(db_index=True)
    code_hash = models.CharField(max_length=64, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    consumed_at = models.DateTimeField(blank=True, null=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "signup_email_codes"
        ordering = ["-created_at"]

    @property
    def is_open(self) -> bool:
        return (
            self.consumed_at is None
            and self.attempts < 5
            and self.expires_at >= timezone.now()
        )


class PasswordResetToken(TimeStampedModel):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="password_reset_tokens",
    )
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    consumed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "password_reset_tokens"

    @property
    def is_valid(self) -> bool:
        return self.consumed_at is None and self.expires_at >= timezone.now()


class UserSession(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sessions",
    )
    refresh_jti = models.CharField(max_length=64, unique=True, db_index=True)
    device = models.CharField(max_length=100, blank=True)
    browser = models.CharField(max_length=100, blank=True)
    operating_system = models.CharField(max_length=100, blank=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    approximate_location = models.CharField(max_length=255, blank=True)
    user_agent = models.TextField(blank=True)
    last_active_at = models.DateTimeField(default=timezone.now, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    revoked_at = models.DateTimeField(blank=True, null=True, db_index=True)

    class Meta:
        db_table = "user_sessions"
        indexes = [
            models.Index(
                fields=["user", "revoked_at"], name="user_sessio_user_id_ae2696_idx"
            ),
            models.Index(
                fields=["user", "expires_at"], name="user_sessio_user_id_60f801_idx"
            ),
        ]

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None and self.expires_at >= timezone.now()
