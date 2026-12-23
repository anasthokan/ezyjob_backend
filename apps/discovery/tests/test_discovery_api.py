import pytest
from django.test import Client


@pytest.mark.django_db
def test_discovery_health_is_served_by_django():
    response = Client().get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["service"] == "job-discovery"
    assert payload["jobs_list"] is True
    assert payload["jobs_recommend"] is True


@pytest.mark.django_db
def test_discovery_filters_contract():
    response = Client().get("/api/filters")
    assert response.status_code == 200
    payload = response.json()
    assert "filters" in payload
    assert "job_boards" in payload
    assert payload["days"] == [1, 3, 7, 30]


@pytest.mark.django_db
def test_discovery_recommend_contract():
    response = Client().get("/api/recommend")
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["service"] == "jobs-recommend"
    assert payload["endpoints"]["listings"]["path"] == "/api/jobs"


@pytest.mark.django_db
def test_django_v1_health_is_unchanged():
    response = Client().get("/health/")
    assert response.status_code == 200
    assert response.json() == {"success": True, "status": "healthy"}
