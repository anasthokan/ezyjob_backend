"""Local development settings."""

from .base import *  # noqa: F403
from .base import env

DEBUG = env.bool("DEBUG", default=True)

# Accept any Host header so public domains / tunnels work without redeploy churn.
_allowed = env.list(
    "ALLOWED_HOSTS",
    default=[
        "*",
        "localhost",
        "127.0.0.1",
        "0.0.0.0",
        "ezyjob-apis.atozeesolutions.com",
        ".atozeesolutions.com",
    ],
)
ALLOWED_HOSTS = ["*"] if "*" in _allowed or not _allowed else _allowed

CORS_ALLOW_ALL_ORIGINS = env.bool("CORS_ALLOW_ALL_ORIGINS", default=True)
CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS",
    default=[
        "https://ezyjob-apis.atozeesolutions.com",
        "http://ezyjob-apis.atozeesolutions.com",
        "https://atozeesolutions.com",
        "https://www.atozeesolutions.com",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
)

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

LOGGING["handlers"]["console"]["formatter"] = "console"  # noqa: F405
LOGGING["loggers"]["django.server"] = {  # noqa: F405
    "handlers": ["console"],
    "level": "INFO",
    "propagate": False,
}
