from apps.applications.views import (
    ApplicationDailyStatsView,
    ApplicationDetailView,
    ApplicationDocumentDeleteView,
    ApplicationDocumentListCreateView,
    ApplicationKanbanView,
    ApplicationListCreateView,
    ApplicationMonthlyStatsView,
    ApplicationStatsView,
    ApplicationStatusesView,
    ApplicationStatusView,
    ApplicationWeeklyStatsView,
    BulkStatusView,
    ContactDetailView,
    ContactListCreateView,
    InterviewDetailView,
    InterviewListCreateView,
    ManualApplicationView,
    NoteDetailView,
    NoteListCreateView,
    PipelineStatsView,
    StatusHistoryView,
)
from apps.core.api.routing import slash_path

application_urlpatterns = [
    *slash_path("", ApplicationListCreateView.as_view(), name="applications"),
    *slash_path("kanban", ApplicationKanbanView.as_view(), name="applications-kanban"),
    *slash_path("stats", ApplicationStatsView.as_view(), name="applications-stats"),
    *slash_path(
        "statistics", ApplicationStatsView.as_view(), name="applications-statistics"
    ),
    *slash_path(
        "statistics/summary",
        ApplicationStatsView.as_view(),
        name="applications-statistics-summary",
    ),
    *slash_path(
        "statistics/daily",
        ApplicationDailyStatsView.as_view(),
        name="applications-statistics-daily",
    ),
    *slash_path(
        "statistics/weekly",
        ApplicationWeeklyStatsView.as_view(),
        name="applications-statistics-weekly",
    ),
    *slash_path(
        "statistics/monthly",
        ApplicationMonthlyStatsView.as_view(),
        name="applications-statistics-monthly",
    ),
    *slash_path(
        "statuses", ApplicationStatusesView.as_view(), name="applications-statuses"
    ),
    *slash_path("manual", ManualApplicationView.as_view(), name="applications-manual"),
    *slash_path("pipeline-stats", PipelineStatsView.as_view(), name="applications-pipeline-stats"),
    *slash_path("bulk-status", BulkStatusView.as_view(), name="applications-bulk-status"),
    *slash_path("<uuid:public_id>", ApplicationDetailView.as_view(), name="application-detail"),
    *slash_path(
        "<uuid:public_id>/status", ApplicationStatusView.as_view(), name="application-status"
    ),
    *slash_path(
        "<uuid:public_id>/status-history",
        StatusHistoryView.as_view(),
        name="application-status-history",
    ),
    *slash_path(
        "<uuid:public_id>/history",
        StatusHistoryView.as_view(),
        name="application-history",
    ),
    *slash_path(
        "<uuid:public_id>/notes", NoteListCreateView.as_view(), name="application-notes"
    ),
    *slash_path(
        "<uuid:public_id>/notes/<uuid:note_id>",
        NoteDetailView.as_view(),
        name="application-note-detail",
    ),
    *slash_path(
        "<uuid:public_id>/contacts",
        ContactListCreateView.as_view(),
        name="application-contacts",
    ),
    *slash_path(
        "<uuid:public_id>/contacts/<uuid:contact_id>",
        ContactDetailView.as_view(),
        name="application-contact-detail",
    ),
    *slash_path(
        "<uuid:public_id>/interviews",
        InterviewListCreateView.as_view(),
        name="application-interviews",
    ),
    *slash_path(
        "<uuid:public_id>/documents",
        ApplicationDocumentListCreateView.as_view(),
        name="application-documents",
    ),
    *slash_path(
        "<uuid:public_id>/documents/<uuid:document_id>",
        ApplicationDocumentDeleteView.as_view(),
        name="application-document-delete",
    ),
]

interview_urlpatterns = [
    *slash_path("<uuid:public_id>", InterviewDetailView.as_view(), name="interview-detail"),
]
