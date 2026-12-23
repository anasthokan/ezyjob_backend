from apps.audit.views import AccountActivityView, AdminAuditLogListView
from apps.core.api.routing import slash_path

admin_urlpatterns = [
    *slash_path("audit-logs", AdminAuditLogListView.as_view(), name="admin-audit-logs"),
]

account_urlpatterns = [
    *slash_path("activity", AccountActivityView.as_view(), name="account-activity"),
]

urlpatterns = [*admin_urlpatterns, *account_urlpatterns]
