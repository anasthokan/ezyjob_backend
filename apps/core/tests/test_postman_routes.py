import json
import re
from pathlib import Path

import pytest
from django.urls import Resolver404, resolve

POSTMAN_DIR = Path(__file__).resolve().parents[3] / "postman"
PLACEHOLDER = "11111111-1111-1111-1111-111111111111"
SKIP_PREFIXES = ("/health", "/api/schema", "/api/docs", "/api/redoc")


def _iter_requests(items):
    for item in items:
        if "item" in item:
            yield from _iter_requests(item["item"])
        elif "request" in item:
            yield item["request"]


def _path_from_request(request) -> str | None:
    url = request.get("url") or {}
    raw = url.get("raw") or ""
    if "{{baseUrl}}" in raw:
        path = raw.split("{{baseUrl}}", 1)[1]
    else:
        path = "/" + "/".join(part for part in url.get("path") or [] if part is not None)
    path = path.split("?")[0]
    path = re.sub(r"\{\{[^}]+\}\}", PLACEHOLDER, path)
    if not path.startswith("/"):
        path = "/" + path
    return path


def _postman_routes():
    routes = []
    for file in sorted(POSTMAN_DIR.glob("*.postman_collection.json")):
        if file.name == "EzyJob.postman_collection.json":
            continue
        payload = json.loads(file.read_text(encoding="utf-8"))
        for request in _iter_requests(payload.get("item") or []):
            path = _path_from_request(request)
            method = (request.get("method") or "GET").upper()
            if path:
                routes.append((method, path, file.name))
    return routes


@pytest.mark.parametrize("method,path,collection", _postman_routes())
def test_postman_route_resolves(method, path, collection):
    try:
        match = resolve(path)
    except Resolver404 as exc:
        pytest.fail(f"{method} {path} from {collection} does not resolve: {exc}")
    view = getattr(match.func, "view_class", None) or getattr(match.func, "cls", None)
    if view is None:
        return
    handler = method.lower()
    assert hasattr(view, handler), (
        f"{method} {path} from {collection} resolves to {view} which has no {handler}()"
    )
