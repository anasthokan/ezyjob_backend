from apps.core.api.routing import slash_path
from apps.employers.views import (
    EmployerAccountProfileView,
    EmployerApplicantDetailView,
    EmployerApplicantListView,
    EmployerApplicantResumeView,
    EmployerApplicantShortlistView,
    EmployerApplicantStatusView,
    EmployerCompanyLogoView,
    EmployerCompanyView,
    EmployerDashboardView,
    EmployerJobCloseView,
    EmployerJobDetailView,
    EmployerJobDuplicateView,
    EmployerJobListCreateView,
    EmployerJobMatchesView,
    EmployerJobPublishView,
    EmployerJobReopenView,
    EmployerTalentSearchView,
)

employer_account_urlpatterns = [
    *slash_path("profile", EmployerAccountProfileView.as_view(), name="employer-profile"),
    *slash_path("company", EmployerCompanyView.as_view(), name="employer-company"),
    *slash_path("company/logo", EmployerCompanyLogoView.as_view(), name="employer-company-logo"),
    *slash_path("dashboard", EmployerDashboardView.as_view(), name="employer-dashboard"),
]

employer_job_urlpatterns = [
    *slash_path("", EmployerJobListCreateView.as_view(), name="employer-jobs"),
    *slash_path("<uuid:public_id>", EmployerJobDetailView.as_view(), name="employer-job-detail"),
    *slash_path("<uuid:public_id>/publish", EmployerJobPublishView.as_view(), name="employer-job-publish"),
    *slash_path("<uuid:public_id>/close", EmployerJobCloseView.as_view(), name="employer-job-close"),
    *slash_path("<uuid:public_id>/reopen", EmployerJobReopenView.as_view(), name="employer-job-reopen"),
    *slash_path("<uuid:public_id>/duplicate", EmployerJobDuplicateView.as_view(), name="employer-job-duplicate"),
    *slash_path("<uuid:public_id>/matches", EmployerJobMatchesView.as_view(), name="employer-job-matches"),
    *slash_path(
        "<uuid:public_id>/applicants",
        EmployerApplicantListView.as_view(),
        name="employer-job-applicants",
    ),
]

employer_applicant_urlpatterns = [
    *slash_path("", EmployerApplicantListView.as_view(), name="employer-applicants"),
    *slash_path("<uuid:public_id>", EmployerApplicantDetailView.as_view(), name="employer-applicant-detail"),
    *slash_path(
        "<uuid:public_id>/status",
        EmployerApplicantStatusView.as_view(),
        name="employer-applicant-status",
    ),
    *slash_path(
        "<uuid:public_id>/shortlist",
        EmployerApplicantShortlistView.as_view(),
        name="employer-applicant-shortlist",
    ),
    *slash_path(
        "<uuid:public_id>/resume",
        EmployerApplicantResumeView.as_view(),
        name="employer-applicant-resume",
    ),
]

employer_talent_urlpatterns = [
    *slash_path("", EmployerTalentSearchView.as_view(), name="employer-talent"),
]

urlpatterns = [
    *employer_account_urlpatterns,
    *employer_job_urlpatterns,
    *employer_applicant_urlpatterns,
    *employer_talent_urlpatterns,
]
