"""In-process Job Discovery FastAPI runtime hosted by Django."""

from __future__ import annotations

import logging
import os
import threading

from django.conf import settings

log = logging.getLogger("apps.discovery")

_LOCK = threading.Lock()
_CLIENT = None


def _prepare_environment() -> None:
    """Fill MYSQL_* from Django DB_* when the Discovery keys are absent."""
    mapping = {
        "MYSQL_HOST": "DB_HOST",
        "MYSQL_PORT": "DB_PORT",
        "MYSQL_USER": "DB_USER",
        "MYSQL_PASSWORD": "DB_PASSWORD",
        "MYSQL_DATABASE": "DB_NAME",
    }
    engine = str((settings.DATABASES.get("default") or {}).get("ENGINE") or "")
    if "mysql" not in engine:
        os.environ.setdefault("SCRAPE_SCHEDULE_ENABLED", "false")
        return
    db = settings.DATABASES["default"]
    values = {
        "DB_HOST": str(db.get("HOST") or ""),
        "DB_PORT": str(db.get("PORT") or "3306"),
        "DB_USER": str(db.get("USER") or ""),
        "DB_PASSWORD": str(db.get("PASSWORD") or ""),
        "DB_NAME": str(db.get("NAME") or ""),
    }
    for dest, src in mapping.items():
        if not (os.getenv(dest) or "").strip() and values.get(src):
            os.environ[dest] = values[src]


def get_client():
    """Return a started FastAPI TestClient for the merged Discovery app."""
    global _CLIENT
    with _LOCK:
        if _CLIENT is not None:
            return _CLIENT
        _prepare_environment()
        from fastapi.testclient import TestClient

        from discovery_api import app

        client = TestClient(app, raise_server_exceptions=False)
        client.__enter__()
        _CLIENT = client
        log.info("Job Discovery FastAPI runtime started inside Django")
        return _CLIENT
