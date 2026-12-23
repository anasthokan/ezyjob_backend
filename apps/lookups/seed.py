"""Idempotent master-data seed used by migrations, tests, and management commands."""

from apps.lookups.models import (
    Country,
    ExperienceLevel,
    JobType,
    Region,
    Skill,
    TargetRole,
    WorkAuthorization,
    WorkModel,
)

COUNTRIES = [
    ("US", "United States", "US", 1),
    ("CA", "Canada", "CA", 2),
    ("GB", "United Kingdom", "GB", 3),
    ("IN", "India", "IN", 4),
    ("DE", "Germany", "DE", 5),
    ("AU", "Australia", "AU", 6),
]

US_REGIONS = [
    ("CA", "California", 1),
    ("NY", "New York", 2),
    ("TX", "Texas", 3),
    ("WA", "Washington", 4),
    ("MA", "Massachusetts", 5),
    ("REMOTE", "Remote", 6),
]

WORK_MODELS = [
    ("REMOTE", "Remote", 1),
    ("HYBRID", "Hybrid", 2),
    ("ONSITE", "On-site", 3),
]

JOB_TYPES = [
    ("FULL_TIME", "Full-time", 1),
    ("PART_TIME", "Part-time", 2),
    ("CONTRACT", "Contract", 3),
    ("INTERNSHIP", "Internship", 4),
]

EXPERIENCE_LEVELS = [
    ("ENTRY", "Entry", 1),
    ("MID", "Mid", 2),
    ("SENIOR", "Senior", 3),
    ("STAFF", "Staff", 4),
    ("PRINCIPAL", "Principal", 5),
]

WORK_AUTHORIZATIONS = [
    ("US_CITIZEN", "U.S. Citizen", 1),
    ("GREEN_CARD", "Green Card", 2),
    ("H1B", "H-1B", 3),
    ("OPT", "F-1 OPT", 4),
    ("EAD", "EAD", 5),
    ("OTHER", "Other", 6),
]

TARGET_ROLES = [
    ("BACKEND", "Backend Engineer", 1),
    ("FRONTEND", "Frontend Engineer", 2),
    ("FULLSTACK", "Full Stack Engineer", 3),
    ("PLATFORM", "Platform Engineer", 4),
    ("DATA", "Data Engineer", 5),
]

SKILLS = [
    ("PYTHON", "Python"),
    ("DJANGO", "Django"),
    ("JAVASCRIPT", "JavaScript"),
    ("TYPESCRIPT", "TypeScript"),
    ("REACT", "React"),
    ("SQL", "SQL"),
    ("MYSQL", "MySQL"),
    ("POSTGRESQL", "PostgreSQL"),
    ("AWS", "AWS"),
    ("DOCKER", "Docker"),
    ("KUBERNETES", "Kubernetes"),
    ("REDIS", "Redis"),
    ("CELERY", "Celery"),
    ("REST", "REST APIs"),
]


def _upsert(model, code, **fields):
    obj, _ = model.objects.update_or_create(code=code, defaults=fields)
    return obj


def seed_lookups() -> None:
    countries = {}
    for code, name, iso, order in COUNTRIES:
        countries[code] = _upsert(
            Country, code, name=name, iso_code=iso, sort_order=order, is_active=True
        )
    us = countries["US"]
    for code, name, order in US_REGIONS:
        Region.objects.update_or_create(
            country=us,
            code=code,
            defaults={"name": name, "sort_order": order, "is_active": True},
        )
    for code, name, order in WORK_MODELS:
        _upsert(WorkModel, code, name=name, sort_order=order, is_active=True)
    for code, name, order in JOB_TYPES:
        _upsert(JobType, code, name=name, sort_order=order, is_active=True)
    for code, name, order in EXPERIENCE_LEVELS:
        _upsert(ExperienceLevel, code, name=name, sort_order=order, is_active=True)
    for code, name, order in WORK_AUTHORIZATIONS:
        _upsert(WorkAuthorization, code, name=name, sort_order=order, is_active=True)
    for code, name, order in TARGET_ROLES:
        _upsert(TargetRole, code, name=name, sort_order=order, is_active=True)
    for index, (code, name) in enumerate(SKILLS, start=1):
        _upsert(Skill, code, name=name, sort_order=index, is_active=True)
