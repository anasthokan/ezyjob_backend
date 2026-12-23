"""Shared constants for the jobs catalog."""

from __future__ import annotations

EZYJOB_PORTAL_PLATFORM = "EzyjobPortal"


def portal_source_id(public_id) -> str:
    return f"{EZYJOB_PORTAL_PLATFORM}-{public_id}"
