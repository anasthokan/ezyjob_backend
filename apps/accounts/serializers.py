"""Auth serializers."""

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from apps.accounts.models import UserRole, UserSession
from apps.profiles.job_seeker import (
    IDENTITY_FIELDS,
    JSONListField,
    JobSeekerProfileFieldsSerializer,
    apply_job_seeker_profile,
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    email_verified = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "public_id",
            "email",
            "first_name",
            "last_name",
            "role",
            "email_verified",
            "date_joined",
        )
        read_only_fields = fields

    def get_email_verified(self, obj) -> bool:
        return obj.email_verified_at is not None


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    role = serializers.ChoiceField(
        choices=UserRole.choices,
        required=False,
        default=UserRole.CANDIDATE,
    )

    def validate_email(self, value: str) -> str:
        email = User.objects.normalize_email(value).strip().lower()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(
                "An account with this email already exists.", code="unique"
            )
        return email

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def validate_role(self, value: str) -> str:
        if value == UserRole.ADMIN:
            raise serializers.ValidationError(
                "Admin accounts cannot be registered via this endpoint.",
                code="invalid_role",
            )
        return value

    def create(self, validated_data):
        role = validated_data.pop("role", UserRole.CANDIDATE)
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
            role=role,
        )
        if role == UserRole.EMPLOYER:
            from apps.employers.models import CompanyProfile, EmployerProfile

            EmployerProfile.objects.get_or_create(user=user)
            CompanyProfile.objects.get_or_create(user=user)
        return user


class CandidateRegisterSerializer(JobSeekerProfileFieldsSerializer, RegisterSerializer):
    """Creates a job seeker and the five-step registration profile."""

    role = serializers.HiddenField(default=UserRole.CANDIDATE)
    verification_code = serializers.CharField(required=False, allow_blank=True, write_only=True)

    def validate(self, attrs):
        extended = any(
            key not in IDENTITY_FIELDS and key not in {"accepted_terms", "verification_code"}
            for key in attrs
        )
        errors = {}
        if extended and attrs.get("accepted_terms") is not True:
            errors["accepted_terms"] = "You must accept the Terms and Privacy Policy."
        if extended and not (attrs.get("first_name") or "").strip():
            errors["first_name"] = "First name is required."
        if extended and not (attrs.get("last_name") or "").strip():
            errors["last_name"] = "Last name is required."
        if errors:
            raise serializers.ValidationError(errors)
        code = (attrs.get("verification_code") or "").strip()
        attrs["verification_code"] = code
        if code:
            from apps.accounts.services import signup_code_is_valid

            if not signup_code_is_valid(attrs["email"], code):
                errors["verification_code"] = "Invalid or expired verification code."
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        from apps.accounts.services import consume_signup_code, verify_email_address

        resume = validated_data.pop("resume", None)
        cover_letter_file = validated_data.pop("cover_letter_file", None)
        avatar = validated_data.pop("avatar", None)
        verification_code = validated_data.pop("verification_code", "")
        profile_data = {
            key: validated_data.pop(key)
            for key in list(validated_data)
            if key not in {"email", "password", "first_name", "last_name", "role"}
        }
        with transaction.atomic():
            user = super().create(validated_data)
            apply_job_seeker_profile(
                user,
                profile_data,
                resume=resume,
                cover_letter_file=cover_letter_file,
                avatar=avatar,
            )
            if verification_code:
                consume_signup_code(user.email, verification_code)
                verify_email_address(user)
        return user


class EmployerRegisterSerializer(RegisterSerializer):
    role = serializers.HiddenField(default=UserRole.EMPLOYER)
    company_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    website = serializers.CharField(max_length=500, required=False, allow_blank=True)
    company_size = serializers.CharField(max_length=64, required=False, allow_blank=True)
    industry = serializers.CharField(max_length=120, required=False, allow_blank=True)
    headquarters = serializers.CharField(max_length=255, required=False, allow_blank=True)
    company_linkedin = serializers.CharField(max_length=500, required=False, allow_blank=True)
    role_title = serializers.CharField(max_length=255, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=40, required=False, allow_blank=True)
    work_auth = JSONListField(
        child=serializers.CharField(allow_blank=True), required=False
    )
    job_title = serializers.CharField(max_length=255, required=False, allow_blank=True)
    job_type = serializers.CharField(max_length=64, required=False, allow_blank=True)
    job_location_type = serializers.CharField(max_length=64, required=False, allow_blank=True)
    salary_range = serializers.CharField(max_length=64, required=False, allow_blank=True)
    job_description = serializers.CharField(required=False, allow_blank=True)
    accepted_terms = serializers.BooleanField(required=False)
    verification_code = serializers.CharField(required=False, allow_blank=True, write_only=True)

    def validate(self, attrs):
        errors = {}
        if (attrs.get("company_name") or "").strip() and attrs.get("accepted_terms") is not True:
            errors["accepted_terms"] = "You must accept the Employer Terms and Hiring Privacy Policy."
        code = (attrs.get("verification_code") or "").strip()
        attrs["verification_code"] = code
        if code:
            from apps.accounts.services import signup_code_is_valid

            if not signup_code_is_valid(attrs["email"], code):
                errors["verification_code"] = "Invalid or expired verification code."
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        from apps.accounts.services import consume_signup_code, verify_email_address
        from apps.employers.registration import apply_employer_registration

        verification_code = validated_data.pop("verification_code", "")
        registration = {
            key: validated_data.pop(key)
            for key in list(validated_data)
            if key not in {"email", "password", "first_name", "last_name", "role"}
        }
        with transaction.atomic():
            user = super().create(validated_data)
            apply_employer_registration(user, registration)
            if verification_code:
                consume_signup_code(user.email, verification_code)
                verify_email_address(user)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = User.objects.normalize_email(attrs["email"]).strip().lower()
        user = authenticate(
            request=self.context.get("request"),
            username=email,
            password=attrs["password"],
        )
        if user is None:
            raise serializers.ValidationError(
                "Invalid email or password.", code="invalid_credentials"
            )
        if not user.is_active:
            raise serializers.ValidationError(
                "This account is inactive.", code="inactive"
            )
        attrs["user"] = user
        return attrs


class GoogleLoginSerializer(serializers.Serializer):
    id_token = serializers.CharField()
    role = serializers.CharField(required=False, allow_blank=True)

    def validate_role(self, value: str) -> str:
        normalized = (value or "").strip().upper()
        if not normalized:
            return UserRole.CANDIDATE
        if normalized == UserRole.ADMIN:
            raise serializers.ValidationError("Admin accounts cannot be created via Google sign-in.")
        if normalized not in {UserRole.CANDIDATE, UserRole.EMPLOYER}:
            raise serializers.ValidationError("Choose candidate or employer.")
        return normalized


class RefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    email = serializers.EmailField()
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value: str) -> str:
        validate_password(value)
        return value


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value: str) -> str:
        validate_password(value)
        return value

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError(
                {"current_password": "Current password is incorrect."}
            )
        return attrs


class VerificationCodeRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    code = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        token = (attrs.get("token") or "").strip()
        code = (attrs.get("code") or "").strip()
        email = (attrs.get("email") or "").strip()
        if token:
            attrs["token"] = token
            return attrs
        if email and code:
            attrs["email"] = email
            attrs["code"] = code
            return attrs
        raise serializers.ValidationError(
            {"token": "A verification token or an email and 6-digit code is required."}
        )


class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField()


class SessionSerializer(serializers.ModelSerializer):
    is_current = serializers.SerializerMethodField()

    class Meta:
        model = UserSession
        fields = (
            "public_id",
            "device",
            "browser",
            "operating_system",
            "ip_address",
            "approximate_location",
            "last_active_at",
            "expires_at",
            "created_at",
            "is_current",
        )

    def get_is_current(self, obj) -> bool:
        current_jti = self.context.get("current_jti")
        return bool(current_jti) and obj.refresh_jti == current_jti
