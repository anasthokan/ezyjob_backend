from apps.core.api.routing import slash_path
from apps.extension.views import (
    AutofillEventView,
    BulkClipView,
    ClipJobView,
    DuplicateCheckView,
    ExtensionProfileView,
    HeartbeatView,
    RegisterView,
)

urlpatterns = [
    *slash_path("register", RegisterView.as_view(), name="extension-register"),
    *slash_path("heartbeat", HeartbeatView.as_view(), name="extension-heartbeat"),
    *slash_path("profile", ExtensionProfileView.as_view(), name="extension-profile"),
    *slash_path(
        "jobs/check-duplicate", DuplicateCheckView.as_view(), name="extension-check-duplicate"
    ),
    *slash_path("jobs/clip", ClipJobView.as_view(), name="extension-clip"),
    *slash_path("jobs/bulk-clip", BulkClipView.as_view(), name="extension-bulk-clip"),
    *slash_path("autofill-events", AutofillEventView.as_view(), name="extension-autofill-events"),
]
