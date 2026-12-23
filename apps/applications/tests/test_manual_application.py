import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status

from apps.applications.models import Application, ApplicationStatusHistory
from apps.documents.services import save_uploaded_document
from apps.lookups.models import JobType, WorkModel
from apps.lookups.seed import seed_lookups

User = get_user_model()


@pytest.fixture
def candidate(api_client, db):
    seed_lookups()
    response = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "tracker@example.com",
            "password": "StrongPass123!",
            "firstName": "Zain",
            "lastName": "Mohammed",
        },
        format="json",
    )
    token = response.json()["data"]["accessToken"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return User.objects.get(email="tracker@example.com")


def _form(**overrides):
    data = {
        "title": "Senior Full Stack Engineer",
        "company": "Google",
        "url": "https://careers.google.com/jobs/123",
        "status": "Applied",
        "jobType": "Full-Time",
        "location": "San Francisco, CA · Remote",
        "salary": "$160,000 - $190,000 / yr",
        "resumeUsed": "Default Resume",
        "contact": "Sarah Jenkins (sarah@google.com)",
        "date": "2026-09-28",
        "deadline": "2026-10-12",
        "notes": "Referral from Alex. Phone screen next week.",
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
def test_manual_add_job_matches_tracker_form(api_client, candidate):
    save_uploaded_document(
        user=candidate,
        upload=SimpleUploadedFile(
            "Zain_Mohammed_Resume.pdf", b"%PDF-1.4 resume", content_type="application/pdf"
        ),
        document_type="resume",
        name="Default Resume",
        set_as_default=True,
    )

    response = api_client.post(
        "/api/v1/applications/manual/", _form(), format="json"
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()["data"]
    assert data["title"] == "Senior Full Stack Engineer"
    assert data["role"] == "Senior Full Stack Engineer"
    assert data["company"] == "Google"
    assert data["companyName"] == "Google"
    assert data["url"] == "https://careers.google.com/jobs/123"
    assert data["status"] == "Applied"
    assert data["statusCode"] == "APPLIED"
    assert data["jobType"] == "Full-Time"
    assert data["location"] == "San Francisco, CA · Remote"
    assert data["salary"] == "$160,000 - $190,000 / yr"
    assert data["resumeUsed"] == "Default Resume"
    assert data["resumeId"]
    assert data["contact"] == "Sarah Jenkins (sarah@google.com)"
    assert data["date"] == "2026-09-28"
    assert data["deadline"] == "2026-10-12"
    assert data["notes"].startswith("Referral from Alex")

    application = Application.objects.get(user=candidate)
    assert application.job_type == JobType.objects.get(code="FULL_TIME")
    assert application.work_model_id is None
    assert application.resume.is_default is True
    assert ApplicationStatusHistory.objects.filter(
        application=application, to_status="APPLIED"
    ).exists()


@pytest.mark.django_db
def test_add_job_requires_title_and_company(api_client, candidate):
    response = api_client.post(
        "/api/v1/applications/",
        {"status": "Applied", "jobType": "Remote"},
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    fields = {item["field"] for item in response.json()["errors"]}
    assert "title" in fields
    assert "company" in fields
    assert not Application.objects.filter(user=candidate).exists()


@pytest.mark.django_db
def test_add_job_maps_bookmarked_status_and_remote_model(api_client, candidate):
    response = api_client.post(
        "/api/v1/applications/manual/",
        _form(
            status="Bookmarked",
            jobType="Remote",
            url="",
            date="",
            deadline="",
            resumeUsed="",
            contact="",
        ),
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()["data"]
    assert data["status"] == "Bookmarked"
    assert data["statusCode"] == "SAVED"
    assert data["jobType"] == "Remote"
    assert data["url"] == ""
    assert data["date"] is None
    assert data["deadline"] is None
    application = Application.objects.get(public_id=data["publicId"])
    assert application.work_model == WorkModel.objects.get(code="REMOTE")
    assert application.job_type_id is None


@pytest.mark.django_db
def test_add_job_can_be_listed_filtered_and_updated(api_client, candidate):
    created = api_client.post("/api/v1/applications/manual/", _form(), format="json")
    public_id = created.json()["data"]["publicId"]

    listed = api_client.get("/api/v1/applications/?status=Applied&jobType=Full-Time")
    assert listed.status_code == status.HTTP_200_OK
    assert listed.json()["data"][0]["company"] == "Google"

    updated = api_client.patch(
        f"/api/v1/applications/{public_id}/",
        {
            "status": "Interviewing",
            "salary": "$180,000 / yr",
            "jobType": "Hybrid",
            "contact": "Jordan Lee",
            "deadline": "2026-11-01",
        },
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK
    body = updated.json()["data"]
    assert body["status"] == "Interviewing"
    assert body["salary"] == "$180,000 / yr"
    assert body["jobType"] == "Hybrid"
    assert body["contact"] == "Jordan Lee"
    assert body["deadline"] == "2026-11-01"
    assert body["title"] == "Senior Full Stack Engineer"
    application = Application.objects.get(public_id=public_id)
    assert application.work_model == WorkModel.objects.get(code="HYBRID")
    assert application.job_type_id is None
    assert ApplicationStatusHistory.objects.filter(
        application=application, from_status="APPLIED", to_status="INTERVIEWING"
    ).exists()


@pytest.mark.django_db
def test_legacy_application_payload_still_works(api_client, candidate):
    response = api_client.post(
        "/api/v1/applications/",
        {
            "role": "Backend Engineer",
            "companyName": "Stripe",
            "statusCode": "APPLIED",
            "compensation": "200000",
            "location": "Remote",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()["data"]
    assert data["title"] == "Backend Engineer"
    assert data["company"] == "Stripe"
    assert data["status"] == "Applied"
    assert data["salary"] == "200000"


@pytest.mark.django_db
def test_add_job_rejects_unknown_status(api_client, candidate):
    response = api_client.post(
        "/api/v1/applications/manual/",
        _form(status="Maybe"),
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    fields = {item["field"] for item in response.json()["errors"]}
    assert "status" in fields
    assert not Application.objects.filter(user=candidate).exists()
