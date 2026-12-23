import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.accounts.models import UserRole
from apps.employers.models import (
    CompanyProfile,
    EmployerJobStatus,
    EmployerProfile,
)
from apps.jobs.constants import EZYJOB_PORTAL_PLATFORM
from apps.jobs.portal import create_portal_job

User = get_user_model()


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        email="admin@ezyjob.test",
        password="Passw0rd!",
        role=UserRole.ADMIN,
        is_staff=True,
        first_name="Super",
        last_name="Admin",
        admin_role_label="Super Admin",
    )


@pytest.fixture
def employer_user(db):
    user = User.objects.create_user(
        email="employer@ezyjob.test",
        password="Passw0rd!",
        role=UserRole.EMPLOYER,
        first_name="Hiring",
        last_name="Lead",
    )
    EmployerProfile.objects.create(user=user, title="VP Talent")
    CompanyProfile.objects.create(
        user=user,
        name="Acme Corp",
        domain="acme.test",
        industry="Software",
        contact_email=user.email,
    )
    return user


@pytest.mark.django_db
def test_admin_dashboard_requires_auth(api):
    response = api.get("/api/v1/admin/dashboard/")
    assert response.status_code in (401, 403)


@pytest.mark.django_db
def test_admin_dashboard_ok(api, admin_user):
    api.force_authenticate(user=admin_user)
    response = api.get("/api/v1/admin/dashboard/")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert "pendingJobs" in body["data"] or "pending_jobs" in body["data"]


@pytest.mark.django_db
def test_employer_publish_goes_pending(api, employer_user):
    company = employer_user.company_profile
    job = create_portal_job(
        employer_company=company,
        posted_by=employer_user,
        title="Backend Engineer",
        description="Build APIs",
        status=EmployerJobStatus.DRAFT,
    )
    assert job.platform == EZYJOB_PORTAL_PLATFORM
    assert job.is_active is False
    api.force_authenticate(user=employer_user)
    response = api.post(f"/api/v1/employer/jobs/{job.public_id}/publish/")
    assert response.status_code == 200
    job.refresh_from_db()
    assert job.status == EmployerJobStatus.PENDING_APPROVAL
    assert job.is_active is False


@pytest.mark.django_db
def test_admin_approve_job(api, admin_user, employer_user):
    company = employer_user.company_profile
    job = create_portal_job(
        employer_company=company,
        posted_by=employer_user,
        title="Backend Engineer",
        description="Build APIs",
        status=EmployerJobStatus.PENDING_APPROVAL,
    )
    api.force_authenticate(user=admin_user)
    response = api.post(f"/api/v1/admin/jobs/{job.public_id}/approve/")
    assert response.status_code == 200
    job.refresh_from_db()
    assert job.status == EmployerJobStatus.ACTIVE
    assert job.is_active is True
    assert job.platform == EZYJOB_PORTAL_PLATFORM


@pytest.mark.django_db
def test_admin_verify_employer(api, admin_user, employer_user):
    company = employer_user.company_profile
    api.force_authenticate(user=admin_user)
    response = api.post(f"/api/v1/admin/employers/{company.public_id}/verify/")
    assert response.status_code == 200
    company.refresh_from_db()
    assert company.verification_status == "verified"
    assert company.account_status == "active"


@pytest.mark.django_db
def test_unapproved_portal_job_hidden_from_candidate_search(api, employer_user):
    company = employer_user.company_profile
    draft = create_portal_job(
        employer_company=company,
        posted_by=employer_user,
        title="Hidden Draft Role",
        description="Should not appear",
        status=EmployerJobStatus.DRAFT,
    )
    pending = create_portal_job(
        employer_company=company,
        posted_by=employer_user,
        title="Hidden Pending Role",
        description="Should not appear until approved",
        status=EmployerJobStatus.PENDING_APPROVAL,
    )
    # Even if is_active was wrongly True, candidate filter must hide non-active status.
    Job = draft.__class__
    Job.objects.filter(pk=pending.pk).update(is_active=True)

    candidate = User.objects.create_user(
        email="seeker-hidden@ezyjob.test",
        password="Passw0rd!",
        role=UserRole.CANDIDATE,
    )
    api.force_authenticate(user=candidate)
    response = api.get("/api/v1/jobs/", {"source": EZYJOB_PORTAL_PLATFORM})
    assert response.status_code == 200
    rows = response.json().get("data") or []
    titles = [row.get("title") for row in rows]
    assert "Hidden Draft Role" not in titles
    assert "Hidden Pending Role" not in titles


@pytest.mark.django_db
def test_approved_portal_job_appears_in_candidate_search(api, admin_user, employer_user):
    company = employer_user.company_profile
    job = create_portal_job(
        employer_company=company,
        posted_by=employer_user,
        title="Portal Search Role",
        description="Visible after approve",
        status=EmployerJobStatus.PENDING_APPROVAL,
    )
    api.force_authenticate(user=admin_user)
    assert api.post(f"/api/v1/admin/jobs/{job.public_id}/approve/").status_code == 200

    candidate = User.objects.create_user(
        email="seeker@ezyjob.test",
        password="Passw0rd!",
        role=UserRole.CANDIDATE,
    )
    api.force_authenticate(user=candidate)
    response = api.get("/api/v1/jobs/", {"source": EZYJOB_PORTAL_PLATFORM})
    assert response.status_code == 200
    body = response.json()
    rows = body.get("data") or body.get("results") or []
    if isinstance(rows, dict):
        rows = rows.get("results") or rows.get("items") or []
    titles = [row.get("title") for row in rows]
    assert "Portal Search Role" in titles
