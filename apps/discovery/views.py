"""Proxy Django requests to the merged Job Discovery FastAPI app."""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from apps.discovery.runtime import get_client

_SKIP_REQUEST_HEADERS = {"host", "content-length"}
_SKIP_RESPONSE_HEADERS = {
    "content-length",
    "transfer-encoding",
    "connection",
    "keep-alive",
}


@method_decorator(csrf_exempt, name="dispatch")
class DiscoveryProxyView(View):
    """Forward the original Job Discovery path, query, body, and headers."""

    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def dispatch(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        client = get_client()
        headers = {
            key: value
            for key, value in request.headers.items()
            if key.lower() not in _SKIP_REQUEST_HEADERS
        }
        upstream = client.request(
            request.method,
            request.get_full_path(),
            content=request.body,
            headers=headers,
        )
        response = HttpResponse(upstream.content, status=upstream.status_code)
        for key, value in upstream.headers.items():
            if key.lower() in _SKIP_RESPONSE_HEADERS:
                continue
            response[key] = value
        return response


@method_decorator(csrf_exempt, name="dispatch")
class DiscoveryDashboardView(DiscoveryProxyView):
    """Serve the Job Discovery dashboard HTML from the merged runtime."""

    def dispatch(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        client = get_client()
        headers = {
            key: value
            for key, value in request.headers.items()
            if key.lower() not in _SKIP_REQUEST_HEADERS
        }
        path = "/dashboard.html" if request.path.endswith("dashboard.html") else "/dashboard"
        if request.GET:
            path = f"{path}?{request.GET.urlencode()}"
        upstream = client.request(request.method, path, headers=headers)
        response = HttpResponse(upstream.content, status=upstream.status_code)
        for key, value in upstream.headers.items():
            if key.lower() in _SKIP_RESPONSE_HEADERS:
                continue
            response[key] = value
        return response
