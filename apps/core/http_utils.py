"""Request metadata helpers."""

from __future__ import annotations


def get_client_ip(request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip() or None
    return request.META.get("REMOTE_ADDR") or None


def parse_user_agent(user_agent: str) -> dict[str, str]:
    ua = (user_agent or "").lower()
    if "edg" in ua:
        browser = "Edge"
    elif "chrome" in ua:
        browser = "Chrome"
    elif "firefox" in ua:
        browser = "Firefox"
    elif "safari" in ua:
        browser = "Safari"
    else:
        browser = "Unknown"

    if "windows" in ua:
        operating_system = "Windows"
    elif "mac os" in ua or "macintosh" in ua:
        operating_system = "macOS"
    elif "android" in ua:
        operating_system = "Android"
    elif "iphone" in ua or "ipad" in ua:
        operating_system = "iOS"
    elif "linux" in ua:
        operating_system = "Linux"
    else:
        operating_system = "Unknown"

    device = (
        "Mobile"
        if any(token in ua for token in ("mobile", "android", "iphone", "ipad"))
        else "Desktop"
    )
    return {
        "browser": browser,
        "operating_system": operating_system,
        "device": device,
    }
