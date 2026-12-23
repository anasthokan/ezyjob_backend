"""Authentication URL routes."""

from apps.accounts.views import (
    CandidateRegisterView,
    ChangePasswordView,
    EmployerRegisterView,
    ForgotPasswordView,
    GoogleLoginView,
    LoginView,
    LogoutAllView,
    LogoutView,
    MeView,
    RegisterView,
    ResendVerificationView,
    ResetPasswordView,
    SessionListView,
    SessionRevokeOthersView,
    SessionRevokeView,
    TokenRefreshView,
    VerificationCodeView,
    VerifyEmailView,
)
from apps.core.api.routing import slash_path

urlpatterns = [
    *slash_path("register", RegisterView.as_view(), name="auth-register"),
    *slash_path("register/candidate", CandidateRegisterView.as_view(), name="auth-register-candidate"),
    *slash_path("register/employer", EmployerRegisterView.as_view(), name="auth-register-employer"),
    *slash_path("login", LoginView.as_view(), name="auth-login"),
    *slash_path("google", GoogleLoginView.as_view(), name="auth-google"),
    *slash_path("token/refresh", TokenRefreshView.as_view(), name="auth-token-refresh"),
    *slash_path("logout", LogoutView.as_view(), name="auth-logout"),
    *slash_path("logout-all", LogoutAllView.as_view(), name="auth-logout-all"),
    *slash_path("forgot-password", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    *slash_path("reset-password", ResetPasswordView.as_view(), name="auth-reset-password"),
    *slash_path("change-password", ChangePasswordView.as_view(), name="auth-change-password"),
    *slash_path("verification-code", VerificationCodeView.as_view(), name="auth-verification-code"),
    *slash_path("verify-email", VerifyEmailView.as_view(), name="auth-verify-email"),
    *slash_path("resend-verification", ResendVerificationView.as_view(), name="auth-resend-verification"),
    *slash_path("me", MeView.as_view(), name="auth-me"),
    *slash_path("sessions", SessionListView.as_view(), name="auth-sessions"),
    *slash_path(
        "sessions/revoke-others",
        SessionRevokeOthersView.as_view(),
        name="auth-sessions-revoke-others",
    ),
    *slash_path(
        "sessions/<uuid:public_id>",
        SessionRevokeView.as_view(),
        name="auth-session-revoke",
    ),
]
