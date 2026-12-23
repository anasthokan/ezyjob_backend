"""Google ID token verification."""

from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from django.conf import settings

from apps.core.exceptions import DomainError

TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"


class GoogleAuthError(DomainError):
    status_code = 400
    default_code = "invalid_google_token"
    default_message = "Google authentication failed."


def verify_google_id_token(id_token: str) -> dict:
    if not id_token:
        raise GoogleAuthError("A Google ID token is required.")
    url = f"{TOKENINFO_URL}?{urlencode({'id_token': id_token})}"
    try:
        with urlopen(url, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise GoogleAuthError("Google authentication failed.") from exc

    email = (payload.get("email") or "").strip().lower()
    verified = payload.get("email_verified") in (True, "true", "1")
    if not email or not verified:
        raise GoogleAuthError("Google account email is missing or unverified.")

    client_id = getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "") or ""
    audience = payload.get("aud")
    if client_id and audience and audience != client_id:
        raise GoogleAuthError("Google authentication failed.")

    return {
        "email": email,
        "subject": payload.get("sub") or "",
        "first_name": payload.get("given_name") or "",
        "last_name": payload.get("family_name") or "",
    }
