import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
def test_health_endpoint(api_client):
    response = api_client.get(reverse("health"))
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"success": True, "status": "healthy"}


@pytest.mark.django_db
def test_health_ready_endpoint(api_client):
    response = api_client.get(reverse("health-ready"))
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"success": True, "status": "ready"}
