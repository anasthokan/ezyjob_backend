import uuid

import pytest
from django.urls import reverse
from rest_framework import status


def test_health_generates_request_id(api_client):
    response = api_client.get(reverse("health"))
    assert response.status_code == status.HTTP_200_OK
    assert response.headers.get("X-Request-ID")
    uuid.UUID(response.headers["X-Request-ID"])


def test_health_echoes_valid_request_id(api_client):
    request_id = "req-phase1-trace-01"
    response = api_client.get(reverse("health"), HTTP_X_REQUEST_ID=request_id)
    assert response.headers.get("X-Request-ID") == request_id


def test_health_rejects_unsafe_request_id(api_client):
    response = api_client.get(
        reverse("health"),
        HTTP_X_REQUEST_ID="bad id with spaces and injection\n",
    )
    generated = response.headers.get("X-Request-ID")
    assert generated
    assert generated != "bad id with spaces and injection\n"
    uuid.UUID(generated)


@pytest.mark.django_db
def test_api_v1_body_includes_request_id(api_client):
    response = api_client.get("/api/v1/")
    body = response.json()
    assert body["success"] is True
    assert body["requestId"]
    assert body["errors"] is None
