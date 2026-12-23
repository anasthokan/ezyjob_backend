from django.utils import timezone

from apps.jobs.models import Company, Job


SAMPLE_JOBS = [
    {
        "source_id": "seed-acme-be-1",
        "company": "Acme Inc",
        "title": "Backend Engineer",
        "location": "San Francisco, CA",
        "state": "California",
        "skills": ["Python", "Django", "MySQL"],
        "platform": "Seed",
        "url": "https://jobs.example.com/acme-be-1",
        "e_verified": "yes",
        "description": "Python, Django, MySQL, AWS. Build APIs for a job-search platform.",
    },
    {
        "source_id": "seed-exlabs-pe-1",
        "company": "Example Labs",
        "title": "Platform Engineer",
        "location": "Remote, United States",
        "state": "Remote",
        "skills": ["Kubernetes", "AWS", "Python"],
        "platform": "Seed",
        "url": "https://jobs.example.com/exlabs-pe-1",
        "e_verified": "yes",
        "description": "Kubernetes, AWS, Python, CI/CD, observability.",
    },
    {
        "source_id": "seed-google-sse-1",
        "company": "Google",
        "title": "Senior Software Engineer",
        "location": "Mountain View, CA",
        "state": "California",
        "skills": ["Distributed Systems", "Python"],
        "platform": "Seed",
        "url": "https://jobs.example.com/google-sse-1",
        "e_verified": "yes",
        "description": "Distributed systems, Python, C++, large-scale backend services.",
    },
    {
        "source_id": "seed-north-fs-1",
        "company": "Northwind",
        "title": "Full Stack Engineer",
        "location": "New York, NY",
        "state": "New York",
        "skills": ["React", "TypeScript", "Django"],
        "platform": "Seed",
        "url": "https://jobs.example.com/north-fs-1",
        "e_verified": "unknown",
        "description": "React, TypeScript, Django, REST APIs.",
    },
]


def seed_jobs() -> None:
    now = timezone.now()
    for item in SAMPLE_JOBS:
        company, _ = Company.objects.get_or_create(
            normalized_name=item["company"].lower(),
            defaults={"name": item["company"]},
        )
        Job.objects.update_or_create(
            source_id=item["source_id"],
            defaults={
                "title": item["title"],
                "company": item["company"],
                "company_ref": company,
                "skills": item["skills"],
                "state": item["state"],
                "location": item["location"],
                "platform": item["platform"],
                "days_ago": 0,
                "url": item["url"],
                "posted_at": now,
                "first_seen_at": now,
                "last_seen_at": now,
                "e_verified": item["e_verified"],
                "e_verify_name": "",
                "description": item["description"],
                "is_active": True,
            },
        )
