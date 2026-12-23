"""API v1 URL routes aligned with ezyjob_apis.docx."""

from django.urls import include, path

from apps.accounts.views import (
    SessionListView,
    SessionRevokeOthersView,
    SessionRevokeView,
    TokenRefreshView,
)
from apps.applications.urls import application_urlpatterns, interview_urlpatterns
from apps.admin_api.urls import admin_api_urlpatterns
from apps.audit.urls import account_urlpatterns as audit_account_urlpatterns
from apps.audit.urls import admin_urlpatterns
from apps.autofill.urls import autofill_urlpatterns
from apps.billing.urls import (
    payment_urlpatterns,
    promotion_urlpatterns,
    subscription_urlpatterns,
    webhook_urlpatterns,
)
from apps.core.api.routing import slash_path
from apps.core.api.views import ApiVersionView
from apps.dashboard.urls import dashboard_urlpatterns, feedback_urlpatterns
from apps.documents.urls import document_urlpatterns, template_urlpatterns
from apps.ezyai.urls import ezyai_urlpatterns
from apps.employers.urls import (
    employer_account_urlpatterns,
    employer_applicant_urlpatterns,
    employer_job_urlpatterns,
    employer_talent_urlpatterns,
)
from apps.jobs.urls import (
    company_urlpatterns,
    job_urlpatterns,
    recommendation_urlpatterns,
    saved_search_urlpatterns,
)
from apps.notifications.urls import (
    notification_urlpatterns,
    preference_urlpatterns,
    reminder_urlpatterns,
)
from apps.offers.urls import compensation_urlpatterns, offer_urlpatterns
from apps.profiles.urls import (
    candidate_urlpatterns,
    onboarding_urlpatterns,
    profile_urlpatterns,
)
from apps.sources.urls import admin_source_urlpatterns

urlpatterns = [
    path("", ApiVersionView.as_view(), name="api-v1-root"),
    path("auth/", include("apps.accounts.urls")),
    *slash_path(
        "auth/refresh-token", TokenRefreshView.as_view(), name="auth-refresh-token"
    ),
    path("candidates/", include(candidate_urlpatterns)),
    path("profile/", include(profile_urlpatterns)),
    path("onboarding/", include(onboarding_urlpatterns)),
    path("lookups/", include("apps.lookups.urls")),
    path("masters/", include("apps.lookups.urls")),
    path("jobs/", include(job_urlpatterns)),
    path("companies/", include(company_urlpatterns)),
    path("saved-searches/", include(saved_search_urlpatterns)),
    path("recommendations/", include(recommendation_urlpatterns)),
    path("applications/", include(application_urlpatterns)),
    path("interviews/", include(interview_urlpatterns)),
    path("documents/", include(document_urlpatterns)),
    path("cover-letter-templates/", include(template_urlpatterns)),
    path("ezyai/", include(ezyai_urlpatterns)),
    path("tools/", include("apps.tools.urls")),
    path("notifications/", include(notification_urlpatterns)),
    path("notification-preferences/", include(preference_urlpatterns)),
    path("reminders/", include(reminder_urlpatterns)),
    path("calendar/", include("apps.calendars.urls")),
    path("offers/", include(offer_urlpatterns)),
    path("compensation/", include(compensation_urlpatterns)),
    path("extension/", include("apps.extension.urls")),
    path("dashboard/", include(dashboard_urlpatterns)),
    path("feedback/", include(feedback_urlpatterns)),
    path("employers/", include(employer_account_urlpatterns)),
    path("employer/jobs/", include(employer_job_urlpatterns)),
    path("employer/applicants/", include(employer_applicant_urlpatterns)),
    path("employer/talent/", include(employer_talent_urlpatterns)),
    path("subscriptions/", include(subscription_urlpatterns)),
    path("payments/", include(payment_urlpatterns)),
    path("webhooks/", include(webhook_urlpatterns)),
    path("promotions/", include(promotion_urlpatterns)),
    path("autofill/", include(autofill_urlpatterns)),
    path("admin/", include(admin_api_urlpatterns)),
    path("admin/", include(admin_urlpatterns)),
    path("admin/", include(admin_source_urlpatterns)),
    path("account/", include(audit_account_urlpatterns)),
    *slash_path("account/sessions", SessionListView.as_view(), name="account-sessions"),
    *slash_path(
        "account/sessions/logout-others",
        SessionRevokeOthersView.as_view(),
        name="account-sessions-logout-others",
    ),
    *slash_path(
        "account/sessions/<uuid:public_id>",
        SessionRevokeView.as_view(),
        name="account-session-revoke",
    ),
]
