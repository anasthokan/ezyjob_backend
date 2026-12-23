from apps.core.api.routing import slash_path
from apps.ezyai.views import (
    JobLinkView,
    LiveSessionView,
    PreferenceView,
    SessionActivateView,
    SessionDetailView,
    SessionImportView,
    SessionListCreateView,
    SessionResumeDownloadView,
    SessionStateView,
    TranscriptView,
)

ezyai_urlpatterns = [
    *slash_path("sessions/state", SessionStateView.as_view(), name="ezyai-session-state"),
    *slash_path(
        "sessions/import", SessionImportView.as_view(), name="ezyai-session-import"
    ),
    *slash_path("sessions", SessionListCreateView.as_view(), name="ezyai-sessions"),
    *slash_path(
        "sessions/<str:session_id>/activate",
        SessionActivateView.as_view(),
        name="ezyai-session-activate",
    ),
    *slash_path(
        "sessions/<str:session_id>/transcript",
        TranscriptView.as_view(),
        name="ezyai-session-transcript",
    ),
    *slash_path(
        "sessions/<str:session_id>/live",
        LiveSessionView.as_view(),
        name="ezyai-session-live",
    ),
    *slash_path(
        "sessions/<str:session_id>/resume",
        SessionResumeDownloadView.as_view(),
        name="ezyai-session-resume",
    ),
    *slash_path(
        "sessions/<str:session_id>",
        SessionDetailView.as_view(),
        name="ezyai-session-detail",
    ),
    *slash_path("preferences", PreferenceView.as_view(), name="ezyai-preferences"),
    *slash_path("job-link", JobLinkView.as_view(), name="ezyai-job-link"),
]
