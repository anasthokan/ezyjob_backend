import pytest
from django.contrib.auth import get_user_model
from rest_framework import status

from apps.lookups.seed import seed_lookups

User = get_user_model()


@pytest.fixture
def seeded_lookups(db):
    seed_lookups()


@pytest.mark.django_db
def test_register_get_returns_method_not_allowed(api_client):
    response = api_client.get("/api/v1/auth/register/")
    assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
    body = response.json()
    assert body["success"] is False
    assert body["errors"][0]["code"] == "method_not_allowed"


@pytest.mark.django_db
def test_register_succeeds_when_throttle_cache_fails(api_client, monkeypatch):
    from rest_framework.throttling import SimpleRateThrottle

    def boom(self, request, view):  # noqa: ARG001
        raise ConnectionError("redis is down")

    monkeypatch.setattr(SimpleRateThrottle, "allow_request", boom)
    response = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "cachefail@example.com",
            "password": "StrongPass123!",
            "firstName": "Pat",
        },
        format="json",
    )
    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["data"]["accessToken"]


@pytest.mark.django_db
def test_register_login_and_me(api_client):
    register = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "candidate@example.com",
            "password": "StrongPass123!",
            "firstName": "Alex",
            "lastName": "Candidate",
        },
        format="json",
    )
    assert register.status_code == status.HTTP_201_CREATED
    body = register.json()
    assert body["success"] is True
    data = body["data"]
    assert data["accessToken"]
    assert data["refreshToken"]
    assert data["user"]["email"] == "candidate@example.com"
    assert data["user"]["firstName"] == "Alex"
    assert data["user"]["publicId"]

    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": "candidate@example.com", "password": "StrongPass123!"},
        format="json",
    )
    assert login.status_code == status.HTTP_200_OK
    token = login.json()["data"]["accessToken"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    me = api_client.get("/api/v1/auth/me/")
    assert me.status_code == status.HTTP_200_OK
    assert me.json()["data"]["email"] == "candidate@example.com"


@pytest.mark.django_db
def test_register_rejects_duplicate_email(api_client):
    User.objects.create_user(email="dup@example.com", password="StrongPass123!")
    response = api_client.post(
        "/api/v1/auth/register/",
        {"email": "dup@example.com", "password": "StrongPass123!"},
        format="json",
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["success"] is False


@pytest.mark.django_db
def test_lookups_are_public(api_client, seeded_lookups):
    response = api_client.get("/api/v1/lookups/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()["data"]
    assert data["countries"]
    assert data["workModels"]
    assert data["jobTypes"]


@pytest.mark.django_db
def test_profile_requires_auth_then_works(api_client):
    denied = api_client.get("/api/v1/profile/")
    assert denied.status_code == status.HTTP_401_UNAUTHORIZED
    register = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "profile@example.com",
            "password": "StrongPass123!",
            "firstName": "Pat",
        },
        format="json",
    )
    token = register.json()["data"]["accessToken"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    profile = api_client.get("/api/v1/profile/")
    assert profile.status_code == status.HTTP_200_OK
    assert profile.json()["data"]["firstName"] == "Pat"
