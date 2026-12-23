import pytest
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()

SOURCE_PAYLOAD = {
    "name": "Greenhouse ATS API",
    "hostLabel": "greenhouse.io API v2",
    "integrationType": "native_api",
    "endpointUrl": "https://harvest.greenhouse.io",
}


def _client_for(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def admin_client(db):
    admin = User.objects.create_superuser(
        email="ops@example.com", password="StrongPass123!"
    )
    return _client_for(admin)


@pytest.fixture
def candidate_client(db):
    user = User.objects.create_user(
        email="candidate@example.com", password="StrongPass123!"
    )
    return _client_for(user)


@pytest.mark.django_db
def test_sources_require_admin(api_client, candidate_client):
    anonymous = api_client.get("/api/v1/admin/sources/")
    assert anonymous.status_code == status.HTTP_401_UNAUTHORIZED

    forbidden = candidate_client.get("/api/v1/admin/sources/")
    assert forbidden.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_source_crud_and_status_toggle(admin_client):
    created = admin_client.post("/api/v1/admin/sources/", SOURCE_PAYLOAD, format="json")
    assert created.status_code == status.HTTP_201_CREATED
    data = created.json()["data"]
    assert data["name"] == "Greenhouse ATS API"
    assert data["code"] == "greenhouse-ats-api"
    assert data["hostLabel"] == "greenhouse.io API v2"
    assert data["integrationType"] == "native_api"
    assert data["integrationTypeLabel"] == "Native API"
    assert data["status"] == "active"
    assert data["isActive"] is True
    assert data["healthStatus"] == "healthy"
    assert data["jobsIngestedPerDay"] == 0
    public_id = data["publicId"]

    listed = admin_client.get("/api/v1/admin/sources/?search=greenhouse")
    assert listed.status_code == status.HTTP_200_OK
    body = listed.json()
    assert body["meta"]["pagination"]["totalRecords"] == 1
    assert body["data"][0]["publicId"] == public_id

    detail = admin_client.get(f"/api/v1/admin/sources/{public_id}/")
    assert detail.status_code == status.HTTP_200_OK
    assert detail.json()["data"]["endpointUrl"] == "https://harvest.greenhouse.io"

    updated = admin_client.patch(
        f"/api/v1/admin/sources/{public_id}/",
        {"hostLabel": "greenhouse.io", "healthStatus": "degrading"},
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK
    assert updated.json()["data"]["hostLabel"] == "greenhouse.io"
    assert updated.json()["data"]["healthStatus"] == "degrading"
    assert updated.json()["data"]["status"] == "active"

    inactive = admin_client.post(
        f"/api/v1/admin/sources/{public_id}/status/",
        {"status": "inactive"},
        format="json",
    )
    assert inactive.status_code == status.HTTP_200_OK
    assert inactive.json()["message"] == "Job source deactivated."
    assert inactive.json()["data"]["status"] == "inactive"
    assert inactive.json()["data"]["isActive"] is False
    assert inactive.json()["data"]["healthStatus"] == "degrading"

    filtered = admin_client.get("/api/v1/admin/sources/?status=inactive")
    assert filtered.json()["meta"]["pagination"]["totalRecords"] == 1

    active = admin_client.post(
        f"/api/v1/admin/sources/{public_id}/status/",
        {"status": "active"},
        format="json",
    )
    assert active.status_code == status.HTTP_200_OK
    assert active.json()["data"]["isActive"] is True

    removed = admin_client.delete(f"/api/v1/admin/sources/{public_id}/")
    assert removed.status_code == status.HTTP_200_OK
    missing = admin_client.get(f"/api/v1/admin/sources/{public_id}/")
    assert missing.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_duplicate_code_and_invalid_status(admin_client):
    first = admin_client.post(
        "/api/v1/admin/sources/",
        {**SOURCE_PAYLOAD, "code": "greenhouse"},
        format="json",
    )
    assert first.status_code == status.HTTP_201_CREATED

    duplicate = admin_client.post(
        "/api/v1/admin/sources/",
        {
            "name": "Greenhouse Copy",
            "code": "greenhouse",
            "integrationType": "native_api",
        },
        format="json",
    )
    assert duplicate.status_code == status.HTTP_400_BAD_REQUEST
    assert duplicate.json()["errors"][0]["field"] == "code"

    public_id = first.json()["data"]["publicId"]
    invalid = admin_client.post(
        f"/api/v1/admin/sources/{public_id}/status/",
        {"status": "paused"},
        format="json",
    )
    assert invalid.status_code == status.HTTP_400_BAD_REQUEST

    missing_type = admin_client.post(
        "/api/v1/admin/sources/",
        {"name": "Missing type"},
        format="json",
    )
    assert missing_type.status_code == status.HTTP_400_BAD_REQUEST
