"""Auth domain services: tokens, sessions, password and email flows."""

from __future__ import annotations

import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.emails import (
    send_password_reset_email,
    send_signup_code_email,
    send_verification_email,
)
from apps.accounts.google import verify_google_id_token
from apps.accounts.models import (
    EmailVerificationToken,
    PasswordResetToken,
    SignupEmailCode,
    UserRole,
    UserSession,
)
from apps.accounts.serializers import UserSerializer
from apps.core.exceptions import DomainError
from apps.core.http_utils import get_client_ip, parse_user_agent
from apps.core.tokens import generate_token, hash_token

User = get_user_model()

VERIFICATION_TTL = timedelta(hours=24)
PASSWORD_RESET_TTL = timedelta(hours=2)
SIGNUP_CODE_TTL = timedelta(minutes=15)


def issue_auth_payload(user, request) -> dict:
    refresh = RefreshToken.for_user(user)
    ua = request.META.get("HTTP_USER_AGENT", "")
    parsed = parse_user_agent(ua)
    lifetime = settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"]
    session = UserSession.objects.create(
        user=user,
        refresh_jti=str(refresh["jti"]),
        device=parsed["device"],
        browser=parsed["browser"],
        operating_system=parsed["operating_system"],
        ip_address=get_client_ip(request),
        user_agent=ua[:4000],
        last_active_at=timezone.now(),
        expires_at=timezone.now() + lifetime,
    )
    return {
        "access_token": str(refresh.access_token),
        "refresh_token": str(refresh),
        "user": UserSerializer(user).data,
        "session_id": str(session.public_id),
    }


def create_verification_token(user) -> str:
    EmailVerificationToken.objects.filter(user=user, consumed_at__isnull=True).update(
        consumed_at=timezone.now()
    )
    raw = generate_token()
    EmailVerificationToken.objects.create(
        user=user,
        token_hash=hash_token(raw),
        expires_at=timezone.now() + VERIFICATION_TTL,
    )
    send_verification_email(user, raw)
    return raw


def create_password_reset_token(user) -> str:
    PasswordResetToken.objects.filter(user=user, consumed_at__isnull=True).update(
        consumed_at=timezone.now()
    )
    raw = generate_token()
    PasswordResetToken.objects.create(
        user=user,
        token_hash=hash_token(raw),
        expires_at=timezone.now() + PASSWORD_RESET_TTL,
    )
    send_password_reset_email(user, raw)
    return raw


def _normalize_email(email: str) -> str:
    return User.objects.normalize_email(email).strip().lower()


def issue_signup_code(email: str) -> str:
    normalized = _normalize_email(email)
    SignupEmailCode.objects.filter(email=normalized, consumed_at__isnull=True).update(
        consumed_at=timezone.now()
    )
    code = f"{secrets.randbelow(1_000_000):06d}"
    SignupEmailCode.objects.create(
        email=normalized,
        code_hash=hash_token(code),
        expires_at=timezone.now() + SIGNUP_CODE_TTL,
    )
    send_signup_code_email(normalized, code)
    return code


def _latest_signup_code(email: str) -> SignupEmailCode | None:
    return (
        SignupEmailCode.objects.filter(email=_normalize_email(email), consumed_at__isnull=True)
        .order_by("-created_at")
        .first()
    )


def signup_code_is_valid(email: str, code: str) -> bool:
    raw = (code or "").strip()
    record = _latest_signup_code(email)
    if record is None or not record.is_open or not raw.isdigit() or len(raw) != 6:
        return False
    if record.code_hash != hash_token(raw):
        record.attempts += 1
        record.save(update_fields=["attempts", "updated_at"])
        return False
    return True


def consume_signup_code(email: str, code: str) -> None:
    if not signup_code_is_valid(email, code):
        raise DomainError(
            "Invalid or expired verification code.",
            code="invalid_code",
            field="verification_code",
        )
    record = _latest_signup_code(email)
    if record is None:
        raise DomainError(
            "Invalid or expired verification code.",
            code="invalid_code",
            field="verification_code",
        )
    record.consumed_at = timezone.now()
    record.save(update_fields=["consumed_at", "updated_at"])


def verify_email_address(user) -> None:
    if user.email_verified_at is None:
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])


def verify_email(raw_token: str):
    token = EmailVerificationToken.objects.filter(token_hash=hash_token(raw_token)).first()
    if token is None or not token.is_valid:
        raise DomainError("Invalid or expired verification token.", code="invalid_token")
    token.consumed_at = timezone.now()
    token.save(update_fields=["consumed_at", "updated_at"])
    user = token.user
    if user.email_verified_at is None:
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
    return user


def reset_password(*, email: str, raw_token: str, new_password: str):
    normalized = User.objects.normalize_email(email).strip().lower()
    token = PasswordResetToken.objects.filter(token_hash=hash_token(raw_token)).first()
    if (
        token is None
        or not token.is_valid
        or token.user.email != normalized
    ):
        raise DomainError("Invalid or expired password reset token.", code="invalid_token")
    user = token.user
    user.set_password(new_password)
    user.save(update_fields=["password"])
    token.consumed_at = timezone.now()
    token.save(update_fields=["consumed_at", "updated_at"])
    UserSession.objects.filter(user=user, revoked_at__isnull=True).update(
        revoked_at=timezone.now()
    )
    return user


def refresh_tokens(raw_refresh: str, request) -> dict:
    try:
        token = RefreshToken(raw_refresh)
        token.check_blacklist()
        user_id = token.get(settings.SIMPLE_JWT["USER_ID_CLAIM"])
        user = User.objects.get(public_id=user_id, is_active=True)
    except (TokenError, User.DoesNotExist, KeyError) as exc:
        raise DomainError(
            "Invalid or expired refresh token.",
            code="invalid_token",
        ) from exc

    old_jti = str(token.get("jti", ""))
    session = UserSession.objects.filter(user=user, refresh_jti=old_jti).first()

    if settings.SIMPLE_JWT.get("ROTATE_REFRESH_TOKENS"):
        try:
            token.blacklist()
        except Exception:
            pass
        new_refresh = RefreshToken.for_user(user)
        if session is not None:
            session.refresh_jti = str(new_refresh["jti"])
            session.last_active_at = timezone.now()
            session.expires_at = timezone.now() + settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"]
            session.save(
                update_fields=["refresh_jti", "last_active_at", "expires_at", "updated_at"]
            )
        else:
            return issue_auth_payload(user, request)
        return {
            "access_token": str(new_refresh.access_token),
            "refresh_token": str(new_refresh),
            "user": UserSerializer(user).data,
            "session_id": str(session.public_id),
        }

    if session is not None:
        session.last_active_at = timezone.now()
        session.save(update_fields=["last_active_at", "updated_at"])
    return {
        "access_token": str(token.access_token),
        "refresh_token": raw_refresh,
        "user": UserSerializer(user).data,
        "session_id": str(session.public_id) if session else None,
    }


def logout(raw_refresh: str) -> None:
    try:
        token = RefreshToken(raw_refresh)
        jti = str(token.get("jti", ""))
        try:
            token.blacklist()
        except Exception:
            pass
        UserSession.objects.filter(refresh_jti=jti, revoked_at__isnull=True).update(
            revoked_at=timezone.now()
        )
    except TokenError as exc:
        raise DomainError("Invalid or expired refresh token.", code="invalid_token") from exc


def logout_all(user) -> None:
    from rest_framework_simplejwt.token_blacklist.models import (
        BlacklistedToken,
        OutstandingToken,
    )

    UserSession.objects.filter(user=user, revoked_at__isnull=True).update(
        revoked_at=timezone.now()
    )
    for outstanding in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=outstanding)


def google_login(id_token: str, request, role: str | None = None) -> dict:
    identity = verify_google_id_token(id_token)
    requested = role if role in {UserRole.CANDIDATE, UserRole.EMPLOYER} else UserRole.CANDIDATE
    user = None
    if identity["subject"]:
        user = User.objects.filter(google_subject=identity["subject"]).first()
    if user is None:
        user = User.objects.filter(email=identity["email"]).first()
        if user is None:
            user = User.objects.create_user(
                email=identity["email"],
                password=None,
                first_name=identity["first_name"],
                last_name=identity["last_name"],
                role=requested,
                email_verified_at=timezone.now(),
            )
            user.set_unusable_password()
            user.save(update_fields=["password"])
            if requested == UserRole.EMPLOYER:
                from apps.employers.models import CompanyProfile, EmployerProfile

                EmployerProfile.objects.get_or_create(user=user)
                CompanyProfile.objects.get_or_create(user=user)
        if identity["subject"] and not user.google_subject:
            user.google_subject = identity["subject"]
        if user.email_verified_at is None:
            user.email_verified_at = timezone.now()
        if identity["first_name"] and not user.first_name:
            user.first_name = identity["first_name"]
        if identity["last_name"] and not user.last_name:
            user.last_name = identity["last_name"]
        user.save()
    elif user.email_verified_at is None:
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
    return issue_auth_payload(user, request)


def current_refresh_jti(request) -> str | None:
    header = request.META.get("HTTP_AUTHORIZATION", "")
    if not header.startswith("Bearer "):
        return None
    raw = header.split(" ", 1)[1].strip()
    try:
        from rest_framework_simplejwt.tokens import AccessToken

        access = AccessToken(raw)
        return access.get("jti")
    except TokenError:
        return None
