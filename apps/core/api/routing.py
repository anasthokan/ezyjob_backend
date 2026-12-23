"""URL helpers that accept optional trailing slashes."""

from django.urls import path


def slash_path(route: str, view, name: str | None = None, kwargs: dict | None = None) -> list:
    """Register a route with and without a trailing slash.

    Frontends often omit the trailing slash. Django's APPEND_SLASH redirect
    drops POST bodies, so both forms must resolve to the same view.
    """
    route = route.strip("/")
    extra = {"kwargs": kwargs} if kwargs else {}
    if not route:
        return [path("", view, name=name, **extra)]
    return [
        path(f"{route}/", view, name=name, **extra),
        path(route, view, **extra),
    ]
