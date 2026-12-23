from __future__ import annotations

import re

from django.contrib.auth import get_user_model

from apps.jobs.models import Job

User = get_user_model()
_TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)
_STOP = frozenset(
    {
        "a",
        "an",
        "and",
        "for",
        "in",
        "of",
        "on",
        "or",
        "the",
        "to",
        "with",
        "at",
        "by",
        "from",
        "as",
        "is",
        "are",
        "be",
        "this",
        "that",
        "will",
        "you",
        "your",
        "our",
        "we",
        "job",
        "role",
        "position",
    }
)


def _keywords(text: str) -> set[str]:
    tokens = {t.lower() for t in _TOKEN_RE.findall(text or "") if len(t) > 2}
    return {t for t in tokens if t not in _STOP}


def candidate_match_score(job: Job, candidate) -> int:
    title_keys = _keywords(job.title)
    desc_keys = _keywords(job.description)
    job_keys = title_keys | desc_keys
    if not job_keys:
        return 0

    overlap = set()
    for exp in candidate.experiences.all()[:20]:
        overlap |= _keywords(exp.title) & job_keys
        overlap |= _keywords(exp.description) & job_keys

    title_overlap = len(_keywords(job.title) & overlap)
    title_factor = min(1.0, title_overlap / max(1, len(title_keys)))

    onboarding = getattr(candidate, "onboarding", None)
    years = getattr(onboarding, "years_of_experience", None) if onboarding else None
    exp_factor = 0.5
    if years is not None:
        if years >= 8:
            exp_factor = 1.0
        elif years >= 4:
            exp_factor = 0.85
        elif years >= 2:
            exp_factor = 0.7
        elif years >= 1:
            exp_factor = 0.55

    keyword_factor = len(overlap) / len(job_keys)
    score = int(round(100 * (0.55 * keyword_factor + 0.3 * title_factor + 0.15 * exp_factor)))
    return max(0, min(100, score))


def job_candidate_matches(job: Job, limit: int = 50) -> list[dict]:
    from apps.accounts.models import UserRole

    candidates = (
        User.objects.filter(role=UserRole.CANDIDATE, is_active=True)
        .prefetch_related("experiences")
        .select_related("onboarding")[:500]
    )
    ranked = []
    for candidate in candidates:
        score = candidate_match_score(job, candidate)
        if score <= 0:
            continue
        ranked.append(
            {
                "candidate_id": str(candidate.public_id),
                "email": candidate.email,
                "first_name": candidate.first_name,
                "last_name": candidate.last_name,
                "match_percent": score,
            }
        )
    ranked.sort(key=lambda item: item["match_percent"], reverse=True)
    return ranked[:limit]
