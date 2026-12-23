"""Helpers for employer-posted jobs stored in the shared jobs table."""

from __future__ import annotations

import uuid

from django.db.models import Q, QuerySet

from apps.employers.models import EmployerJobStatus, WorkMode
from apps.jobs.constants import EZYJOB_PORTAL_PLATFORM, portal_source_id
from apps.jobs.models import Job


def create_portal_job(*, posted_by, employer_company, title: str, **fields) -> Job:
    """Create an EzyjobPortal job row. Only admin-approved rows are candidate-visible."""
    public_id = fields.pop("public_id", None) or uuid.uuid4()
    # Employers cannot self-publish live; create/update always start non-active unless ACTIVE.
    status = fields.pop("status", EmployerJobStatus.DRAFT) or EmployerJobStatus.DRAFT
    if status == EmployerJobStatus.ACTIVE:
        # Active is reserved for admin approve; coerce create helpers that pass ACTIVE in tests
        # only when explicitly intended. Keep as-is for approve-path factories.
        pass
    e_verify = fields.pop("e_verify", None)
    application_url = fields.pop("application_url", None)
    if application_url is not None and "url" not in fields:
        fields["url"] = application_url or ""

    is_live = status == EmployerJobStatus.ACTIVE
    job = Job(
        public_id=public_id,
        source_id=portal_source_id(public_id),
        platform=EZYJOB_PORTAL_PLATFORM,
        posted_by=posted_by,
        employer_company=employer_company,
        company=(employer_company.name if employer_company else "") or "",
        title=title,
        status=status,
        is_active=is_live,
        work_mode=fields.pop("work_mode", WorkMode.REMOTE) or WorkMode.REMOTE,
        currency=fields.pop("currency", "USD") or "USD",
        **fields,
    )
    if e_verify is not None:
        job.e_verify = bool(e_verify)
    job.save()
    return job


def portal_jobs_qs() -> QuerySet[Job]:
    return Job.objects.filter(platform=EZYJOB_PORTAL_PLATFORM)


def candidate_visible_jobs_qs(qs: QuerySet[Job] | None = None) -> QuerySet[Job]:
    """
    Jobs visible to candidates.

    Non-portal jobs: is_active=True.
    EzyjobPortal jobs: only after admin approval (status=active AND is_active=True).
    Draft / pending_approval / paused / rejected / closed portal posts are hidden.
    """
    base = qs if qs is not None else Job.objects.all()
    return base.filter(is_active=True).exclude(
        Q(platform=EZYJOB_PORTAL_PLATFORM) & ~Q(status=EmployerJobStatus.ACTIVE)
    )
