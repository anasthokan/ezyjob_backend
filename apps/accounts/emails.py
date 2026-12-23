"""Authentication emails."""

from django.conf import settings
from django.core.mail import send_mail


def send_verification_email(user, raw_token: str) -> None:
    send_mail(
        subject="Verify your EzyJob email",
        message=(
            f"Hi {user.first_name or 'there'},\n\n"
            "Use this token to verify your email address:\n"
            f"{raw_token}\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )


def send_signup_code_email(email: str, code: str) -> None:
    send_mail(
        subject="Your EzyJob verification code",
        message=(
            "Use this 6-digit code to finish creating your EzyJob account:\n"
            f"{code}\n\n"
            "The code expires in 15 minutes.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=True,
    )


def send_password_reset_email(user, raw_token: str) -> None:
    send_mail(
        subject="Reset your EzyJob password",
        message=(
            f"Hi {user.first_name or 'there'},\n\n"
            "Use this token to reset your password:\n"
            f"{raw_token}\n"
            "If you did not request this, you can ignore this email.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
