from apps.core.api.routing import slash_path
from apps.sources.views import (
    JobSourceDetailView,
    JobSourceListCreateView,
    JobSourceStatusView,
)

admin_source_urlpatterns = [
    *slash_path("sources", JobSourceListCreateView.as_view(), name="admin-sources"),
    *slash_path(
        "sources/<uuid:public_id>/status",
        JobSourceStatusView.as_view(),
        name="admin-source-status",
    ),
    *slash_path(
        "sources/<uuid:public_id>",
        JobSourceDetailView.as_view(),
        name="admin-source-detail",
    ),
]
