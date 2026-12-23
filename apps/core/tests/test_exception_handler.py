import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.test import APIRequestFactory

from apps.core.exception_handler import custom_exception_handler
from apps.core.request_context import set_request_id


def test_post_health_returns_method_not_allowed_envelope(api_client):
    response = api_client.post(reverse("health"))
    assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
    body = response.json()
    assert body["success"] is False
    assert body["data"] is None
    assert body["errors"]
    assert body["requestId"]
    assert "traceback" not in str(body).lower()


def test_not_found_exception_shape():
    set_request_id("req-not-found-test")
    factory = APIRequestFactory()
    request = factory.get("/api/v1/missing/")
    response = custom_exception_handler(NotFound(), {"request": request, "view": None})
    assert response.status_code == 404
    assert response.data["success"] is False
    assert response.data["errors"][0]["code"] in {"not_found", "does_not_exist"}


def test_validation_error_uses_camel_case_fields():
    set_request_id("req-validation-test")
    factory = APIRequestFactory()
    request = factory.post("/api/v1/")
    exc = ValidationError({"first_name": ["This field is required."]})
    response = custom_exception_handler(exc, {"request": request, "view": None})
    assert response.status_code == 400
    assert response.data["errors"][0]["field"] == "firstName"


def test_unexpected_exception_does_not_leak_internals():
    set_request_id("req-unexpected-test")
    factory = APIRequestFactory()
    request = factory.get("/api/v1/")
    response = custom_exception_handler(
        RuntimeError("SELECT password FROM users WHERE secret='abc'"),
        {"request": request, "view": None},
    )
    assert response.status_code == 500
    body = str(response.data)
    assert "SELECT" not in body
    assert "password" not in body.lower() or "unexpected" in body.lower()
    assert (
        response.data["message"]
        == "An unexpected error occurred. Please try again later."
    )


@pytest.mark.django_db
def test_unknown_api_route_returns_json_when_debug_false(api_client, settings):
    settings.DEBUG = False
    response = api_client.get("/api/v1/does-not-exist/")
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["requestId"]
    assert body["errors"][0]["code"] == "not_found"
