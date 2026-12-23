import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
def test_api_v1_root_uses_camel_case(api_client):
    response = api_client.get("/api/v1/")
    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert "requestId" in body
    assert "serviceName" in body["data"]
    assert body["data"]["serviceName"] == "ezyjob"
    assert "service_name" not in body["data"]
    assert "request_id" not in body


@pytest.mark.django_db
def test_schema_is_public(api_client):
    response = api_client.get(reverse("schema"))
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_swagger_docs_are_public(api_client):
    response = api_client.get(reverse("swagger-ui"))
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_redoc_is_public(api_client):
    response = api_client.get(reverse("redoc"))
    assert response.status_code == status.HTTP_200_OK
