"""Authentication HTTP views."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.models import UserRole, UserSession
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    GoogleLoginSerializer,
    LoginSerializer,
    LogoutSerializer,
    RefreshSerializer,
    CandidateRegisterSerializer,
    EmployerRegisterSerializer,
    RegisterSerializer,
    ResendVerificationSerializer,
    VerificationCodeRequestSerializer,
    ResetPasswordSerializer,
    SessionSerializer,
    UserSerializer,
    VerifyEmailSerializer,
)
from apps.accounts.services import (
    create_password_reset_token,
    create_verification_token,
    google_login,
    issue_auth_payload,
    issue_signup_code,
    logout,
    logout_all,
    refresh_tokens,
    reset_password,
    verify_email,
)
from apps.core.exceptions import NotFoundError
from apps.core.responses import created_response, success_response
from apps.profiles.job_seeker import build_job_seeker_profile
from apps.core.throttles import (
    LoginThrottle,
    PasswordResetThrottle,
    RegisterThrottle,
    ResendVerificationThrottle,
)

User = get_user_model()


def _maybe_debug_token(payload: dict, raw_token: str | None, key: str) -> dict:
    if raw_token and settings.DEBUG:
        payload[key] = raw_token
    return payload


class RegisterView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [RegisterThrottle]
    serializer_class = RegisterSerializer

    def _serializer_class_for(self, request):
        if self.serializer_class is not RegisterSerializer:
            return self.serializer_class
        role = request.data.get("role") or UserRole.CANDIDATE
        if str(role).upper() == UserRole.CANDIDATE:
            return CandidateRegisterSerializer
        return self.serializer_class

    @extend_schema(tags=["Authentication"], request=RegisterSerializer, auth=[])
    def post(self, request):
        serializer_class = self._serializer_class_for(request)
        serializer = serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        user.refresh_from_db()
        raw_token = None if user.email_verified_at else create_verification_token(user)
        payload = issue_auth_payload(user, request)
        if serializer_class is CandidateRegisterSerializer:
            payload["job_seeker_profile"] = build_job_seeker_profile(user)
        _maybe_debug_token(payload, raw_token, "email_verification_token")
        return created_response(data=payload, message="Account created successfully.")


class CandidateRegisterView(RegisterView):
    serializer_class = CandidateRegisterSerializer

    @extend_schema(tags=["Authentication"], request=CandidateRegisterSerializer, auth=[])
    def post(self, request):
        return super().post(request)


class EmployerRegisterView(RegisterView):
    serializer_class = EmployerRegisterSerializer

    @extend_schema(tags=["Authentication"], request=EmployerRegisterSerializer, auth=[])
    def post(self, request):
        return super().post(request)


class LoginView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    @extend_schema(tags=["Authentication"], request=LoginSerializer, auth=[])
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        payload = issue_auth_payload(serializer.validated_data["user"], request)
        return success_response(data=payload, message="Logged in successfully.")


class GoogleLoginView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    @extend_schema(tags=["Authentication"], request=GoogleLoginSerializer, auth=[])
    def post(self, request):
        serializer = GoogleLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = google_login(
            serializer.validated_data["id_token"],
            request,
            role=serializer.validated_data.get("role"),
        )
        return success_response(data=payload, message="Logged in successfully.")


class TokenRefreshView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Authentication"], request=RefreshSerializer, auth=[])
    def post(self, request):
        serializer = RefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = refresh_tokens(serializer.validated_data["refresh"], request)
        return success_response(data=payload, message="Token refreshed successfully.")


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Authentication"], request=LogoutSerializer)
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        logout(serializer.validated_data["refresh"])
        return success_response(data={}, message="Logged out successfully.")


class LogoutAllView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Authentication"])
    def post(self, request):
        logout_all(request.user)
        return success_response(data={}, message="All sessions have been revoked.")


class ForgotPasswordView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetThrottle]

    @extend_schema(tags=["Authentication"], request=ForgotPasswordSerializer, auth=[])
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email(serializer.validated_data["email"]).strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        payload = {}
        if user is not None:
            raw = create_password_reset_token(user)
            _maybe_debug_token(payload, raw, "password_reset_token")
        return success_response(
            data=payload,
            message="If an account exists for this email, a reset link has been sent.",
        )


class ResetPasswordView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetThrottle]

    @extend_schema(tags=["Authentication"], request=ResetPasswordSerializer, auth=[])
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reset_password(
            email=serializer.validated_data["email"],
            raw_token=serializer.validated_data["token"],
            new_password=serializer.validated_data["new_password"],
        )
        return success_response(data={}, message="Password reset successfully.")


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Authentication"], request=ChangePasswordSerializer)
    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        logout_all(request.user)
        payload = issue_auth_payload(request.user, request)
        return success_response(data=payload, message="Password changed successfully.")


class VerificationCodeView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ResendVerificationThrottle]

    @extend_schema(tags=["Authentication"], request=VerificationCodeRequestSerializer, auth=[])
    def post(self, request):
        serializer = VerificationCodeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email(serializer.validated_data["email"]).strip().lower()
        if User.objects.filter(email=email).exists():
            from apps.core.exceptions import ConflictError

            raise ConflictError(
                "An account with this email already exists.",
                code="unique",
                field="email",
            )
        code = issue_signup_code(email)
        payload = {}
        _maybe_debug_token(payload, code, "verification_code")
        return success_response(data=payload, message="Verification code sent.")


class VerifyEmailView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Authentication"], request=VerifyEmailSerializer, auth=[])
    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token = serializer.validated_data.get("token") or ""
        if token:
            user = verify_email(token)
            return success_response(
                data=UserSerializer(user).data, message="Email verified successfully."
            )
        from apps.accounts.services import signup_code_is_valid

        email = User.objects.normalize_email(serializer.validated_data["email"]).strip().lower()
        code = serializer.validated_data["code"]
        if not signup_code_is_valid(email, code):
            from apps.core.exceptions import DomainError

            raise DomainError(
                "Invalid or expired verification code.",
                code="invalid_code",
                field="code",
            )
        return success_response(
            data={"email": email, "verified": True},
            message="Verification code accepted.",
        )


class ResendVerificationView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ResendVerificationThrottle]

    @extend_schema(tags=["Authentication"], request=ResendVerificationSerializer, auth=[])
    def post(self, request):
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email(serializer.validated_data["email"]).strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        payload = {}
        if user is not None and user.email_verified_at is None:
            raw = create_verification_token(user)
            _maybe_debug_token(payload, raw, "email_verification_token")
        return success_response(
            data=payload,
            message="If an unverified account exists for this email, a new link has been sent.",
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Authentication"])
    def get(self, request):
        return success_response(
            data=UserSerializer(request.user).data,
            message="Current user retrieved successfully.",
        )


class SessionListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Authentication"])
    def get(self, request):
        sessions = UserSession.objects.filter(
            user=request.user, revoked_at__isnull=True
        ).order_by("-last_active_at")
        serializer = SessionSerializer(sessions, many=True)
        return success_response(data=serializer.data, message="Sessions retrieved successfully.")


class SessionRevokeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Authentication"])
    def delete(self, request, public_id):
        session = UserSession.objects.filter(
            user=request.user, public_id=public_id
        ).first()
        if session is None:
            raise NotFoundError("Session not found.")
        if session.revoked_at is None:
            session.revoked_at = timezone.now()
            session.save(update_fields=["revoked_at", "updated_at"])
        return success_response(data={}, message="Session revoked successfully.")


class SessionRevokeOthersView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Authentication"])
    def post(self, request):
        UserSession.objects.filter(user=request.user, revoked_at__isnull=True).update(
            revoked_at=timezone.now()
        )
        return success_response(data={}, message="Other sessions have been revoked.")
