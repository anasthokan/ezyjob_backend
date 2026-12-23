"""Root URL configuration."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.permissions import AllowAny

from apps.core.api.views import HealthReadyView, HealthView

_schema_kwargs = {
    "permission_classes": [AllowAny],
    "authentication_classes": [],
}

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", HealthView.as_view(), name="health"),
    path("health/ready/", HealthReadyView.as_view(), name="health-ready"),
    path("api/schema/", SpectacularAPIView.as_view(**_schema_kwargs), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema", **_schema_kwargs),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema", **_schema_kwargs),
        name="redoc",
    ),
    path("api/v1/", include("apps.core.api.urls")),
    path("", include("apps.discovery.urls")),
]

handler404 = "apps.core.http.not_found"
handler500 = "apps.core.http.server_error"

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
