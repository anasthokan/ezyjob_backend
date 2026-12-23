from apps.core.api.routing import slash_path
from apps.dashboard.views import DashboardSummaryView, FeedbackView

dashboard_urlpatterns = [
    *slash_path("summary", DashboardSummaryView.as_view(), name="dashboard-summary"),
]

feedback_urlpatterns = [
    *slash_path("", FeedbackView.as_view(), name="feedback"),
]
