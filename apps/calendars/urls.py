from apps.calendars.views import (
    CalendarSyncView,
    ConnectionDeleteView,
    ConnectionListView,
    GoogleConnectView,
    MicrosoftConnectView,
    OAuthCallbackView,
    UpcomingEventsView,
)
from apps.core.api.routing import slash_path

urlpatterns = [
    *slash_path("connections", ConnectionListView.as_view(), name="calendar-connections"),
    *slash_path("google/connect", GoogleConnectView.as_view(), name="calendar-google-connect"),
    *slash_path(
        "google/callback",
        OAuthCallbackView.as_view(),
        name="calendar-google-callback",
        kwargs={"provider": "google"},
    ),
    *slash_path(
        "microsoft/connect", MicrosoftConnectView.as_view(), name="calendar-microsoft-connect"
    ),
    *slash_path(
        "microsoft/callback",
        OAuthCallbackView.as_view(),
        name="calendar-microsoft-callback",
        kwargs={"provider": "microsoft"},
    ),
    *slash_path(
        "connections/<uuid:public_id>",
        ConnectionDeleteView.as_view(),
        name="calendar-connection-delete",
    ),
    *slash_path("sync", CalendarSyncView.as_view(), name="calendar-sync"),
    *slash_path("upcoming", UpcomingEventsView.as_view(), name="calendar-upcoming"),
]
