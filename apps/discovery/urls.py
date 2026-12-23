from django.urls import re_path

from apps.discovery.views import DiscoveryDashboardView, DiscoveryProxyView

# Original Job Discovery contracts. /api/v1, /api/docs, /api/schema, and
# /api/redoc stay on the Django REST API.
DISCOVERY_API_PREFIXES = (
    "health",
    "filters",
    "sources",
    "jobs",
    "usajobs",
    "scrape",
    "everify",
    "h1b",
    "ezy-lens",
    "recommend",
    "candidates",
    "resume",
    "ats",
    "cv",
    "convert",
)

_prefix = "|".join(DISCOVERY_API_PREFIXES)

urlpatterns = [
    re_path(
        rf"^api/(?:{_prefix})(?:/.*)?$",
        DiscoveryProxyView.as_view(),
        name="discovery-api",
    ),
    re_path(
        r"^dashboard/?$",
        DiscoveryDashboardView.as_view(),
        name="discovery-dashboard",
    ),
    re_path(
        r"^dashboard\.html$",
        DiscoveryDashboardView.as_view(),
        name="discovery-dashboard-html",
    ),
]
