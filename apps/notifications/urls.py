from apps.core.api.routing import slash_path
from apps.notifications.views import (
    ClearReadView,
    NotificationDeleteView,
    NotificationListView,
    NotificationReadView,
    PreferenceView,
    ReadAllView,
    ReminderCompleteView,
    ReminderDetailView,
    ReminderListCreateView,
    ReminderSnoozeView,
    UnreadCountView,
)

notification_urlpatterns = [
    *slash_path("", NotificationListView.as_view(), name="notifications"),
    *slash_path("unread-count", UnreadCountView.as_view(), name="notifications-unread-count"),
    *slash_path("read-all", ReadAllView.as_view(), name="notifications-read-all"),
    *slash_path("clear-read", ClearReadView.as_view(), name="notifications-clear-read"),
    *slash_path(
        "<uuid:public_id>/read", NotificationReadView.as_view(), name="notification-read"
    ),
    *slash_path("<uuid:public_id>", NotificationDeleteView.as_view(), name="notification-delete"),
]

preference_urlpatterns = [
    *slash_path("", PreferenceView.as_view(), name="notification-preferences"),
]

reminder_urlpatterns = [
    *slash_path("", ReminderListCreateView.as_view(), name="reminders"),
    *slash_path("<uuid:public_id>", ReminderDetailView.as_view(), name="reminder-detail"),
    *slash_path(
        "<uuid:public_id>/complete", ReminderCompleteView.as_view(), name="reminder-complete"
    ),
    *slash_path("<uuid:public_id>/snooze", ReminderSnoozeView.as_view(), name="reminder-snooze"),
]
