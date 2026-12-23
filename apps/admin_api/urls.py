from apps.admin_api.views import (
    AdminCandidateClearFlagView,
    AdminCandidateDetailView,
    AdminCandidateListView,
    AdminCandidateNotesView,
    AdminCandidateReactivateView,
    AdminCandidateSubscriptionView,
    AdminCandidateSuspendView,
    AdminDashboardView,
    AdminEmployerDetailView,
    AdminEmployerListCreateView,
    AdminEmployerReactivateView,
    AdminEmployerSuspendView,
    AdminEmployerVerifyView,
    AdminFeedbackDetailView,
    AdminFeedbackListView,
    AdminJobApproveView,
    AdminJobListView,
    AdminJobRejectView,
    AdminPromoDetailView,
    AdminPromoListCreateView,
    AdminSourceRefreshView,
    AdminSourceSyncView,
    AdminTeamListCreateView,
)
from apps.core.api.routing import slash_path

admin_api_urlpatterns = [
    *slash_path("dashboard", AdminDashboardView.as_view(), name="admin-dashboard"),
    *slash_path("candidates", AdminCandidateListView.as_view(), name="admin-candidates"),
    *slash_path(
        "candidates/<uuid:public_id>",
        AdminCandidateDetailView.as_view(),
        name="admin-candidate-detail",
    ),
    *slash_path(
        "candidates/<uuid:public_id>/suspend",
        AdminCandidateSuspendView.as_view(),
        name="admin-candidate-suspend",
    ),
    *slash_path(
        "candidates/<uuid:public_id>/reactivate",
        AdminCandidateReactivateView.as_view(),
        name="admin-candidate-reactivate",
    ),
    *slash_path(
        "candidates/<uuid:public_id>/clear-flag",
        AdminCandidateClearFlagView.as_view(),
        name="admin-candidate-clear-flag",
    ),
    *slash_path(
        "candidates/<uuid:public_id>/notes",
        AdminCandidateNotesView.as_view(),
        name="admin-candidate-notes",
    ),
    *slash_path(
        "candidates/<uuid:public_id>/subscription",
        AdminCandidateSubscriptionView.as_view(),
        name="admin-candidate-subscription",
    ),
    *slash_path("employers", AdminEmployerListCreateView.as_view(), name="admin-employers"),
    *slash_path(
        "employers/<uuid:public_id>",
        AdminEmployerDetailView.as_view(),
        name="admin-employer-detail",
    ),
    *slash_path(
        "employers/<uuid:public_id>/verify",
        AdminEmployerVerifyView.as_view(),
        name="admin-employer-verify",
    ),
    *slash_path(
        "employers/<uuid:public_id>/suspend",
        AdminEmployerSuspendView.as_view(),
        name="admin-employer-suspend",
    ),
    *slash_path(
        "employers/<uuid:public_id>/reactivate",
        AdminEmployerReactivateView.as_view(),
        name="admin-employer-reactivate",
    ),
    *slash_path("jobs", AdminJobListView.as_view(), name="admin-jobs"),
    *slash_path(
        "jobs/<uuid:public_id>/approve",
        AdminJobApproveView.as_view(),
        name="admin-job-approve",
    ),
    *slash_path(
        "jobs/<uuid:public_id>/reject",
        AdminJobRejectView.as_view(),
        name="admin-job-reject",
    ),
    *slash_path("promotions", AdminPromoListCreateView.as_view(), name="admin-promotions"),
    *slash_path(
        "promotions/<str:code>",
        AdminPromoDetailView.as_view(),
        name="admin-promotion-detail",
    ),
    *slash_path("users", AdminTeamListCreateView.as_view(), name="admin-users"),
    *slash_path("feedback", AdminFeedbackListView.as_view(), name="admin-feedback"),
    *slash_path(
        "feedback/<uuid:public_id>",
        AdminFeedbackDetailView.as_view(),
        name="admin-feedback-detail",
    ),
    *slash_path(
        "sources/refresh",
        AdminSourceRefreshView.as_view(),
        name="admin-sources-refresh",
    ),
    *slash_path(
        "sources/<uuid:public_id>/sync",
        AdminSourceSyncView.as_view(),
        name="admin-source-sync",
    ),
]

urlpatterns = admin_api_urlpatterns
