"""Persist the employer signup form onto company, lead, and optional first job."""

from __future__ import annotations

import re

from apps.employers.models import (
    CompanyProfile,
    EmployerJobStatus,
    EmployerProfile,
    WorkMode,
)
from apps.jobs.models import Job
from apps.jobs.portal import create_portal_job


def work_mode_for(label: str) -> str:
    text = (label or "").lower()
    if "hybrid" in text:
        return WorkMode.HYBRID
    if "on-site" in text or "onsite" in text or "on site" in text:
        return WorkMode.ONSITE
    return WorkMode.REMOTE


def parse_salary_range(text: str) -> tuple[int | None, int | None]:
    numbers: list[int] = []
    for match in re.finditer(r"\$?\s*(\d[\d,]*)(\s*[kK])?", text or ""):
        value = int(match.group(1).replace(",", ""))
        if match.group(2):
            value *= 1000
        numbers.append(value)
    if not numbers:
        return None, None
    if len(numbers) == 1:
        return numbers[0], numbers[0]
    return numbers[0], numbers[1]


def apply_employer_registration(user, data: dict) -> Job | None:
    profile, _ = EmployerProfile.objects.get_or_create(user=user)
    company, _ = CompanyProfile.objects.get_or_create(user=user)

    profile_fields = []
    if "phone" in data:
        profile.phone = (data.get("phone") or "").strip()
        profile_fields.append("phone")
    if "role_title" in data:
        profile.title = (data.get("role_title") or "").strip()
        profile_fields.append("title")
    if profile_fields:
        profile.save(update_fields=[*profile_fields, "updated_at"])

    company.name = (data.get("company_name") or company.name or "").strip()
    company.website = (data.get("website") or "").strip()
    company.company_size = (data.get("company_size") or "").strip()
    company.industry = (data.get("industry") or "").strip()
    company.location = (data.get("headquarters") or "").strip()
    company.linkedin_url = (data.get("company_linkedin") or "").strip()
    company.contact_email = user.email
    company.contact_phone = profile.phone
    if "work_auth" in data:
        company.accepted_work_authorizations = [
            item.strip() for item in data.get("work_auth") or [] if (item or "").strip()
        ]
    if data.get("accepted_terms") is True:
        company.accepted_terms = True
    if company.website and not company.domain:
        from urllib.parse import urlparse

        raw = company.website
        if "://" not in raw:
            raw = f"https://{raw}"
        company.domain = urlparse(raw).netloc.lower().removeprefix("www.")
    company.save()

    title = (data.get("job_title") or "").strip()
    if not title:
        return None
    description = (data.get("job_description") or "").strip()
    salary_range = (data.get("salary_range") or "").strip()
    salary_min, salary_max = parse_salary_range(salary_range)
    if salary_range and salary_min is None:
        description = f"Compensation: {salary_range}\n{description}".strip()
    return create_portal_job(
        posted_by=user,
        employer_company=company,
        title=title,
        description=description,
        location=(data.get("job_location_type") or "").strip(),
        work_mode=work_mode_for(data.get("job_location_type") or ""),
        employment_type=(data.get("job_type") or "").strip(),
        salary_min=salary_min,
        salary_max=salary_max,
        status=EmployerJobStatus.DRAFT,
    )
