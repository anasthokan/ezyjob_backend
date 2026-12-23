from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from apps.core.query import query_bool, query_get, query_int
from apps.jobs.models import Job
from apps.jobs.portal import candidate_visible_jobs_qs


def apply_job_filters(qs, request_or_params, *, from_request=True):
    if from_request:
        request = request_or_params

        def get(*names, default=None):
            return query_get(request, *names, default=default)

        def get_bool(*names, default=None):
            return query_bool(request, *names, default=default)

        def get_int(*names, default=None):
            return query_int(request, *names, default=default)
    else:
        params = request_or_params

        def get(*names, default=None):
            for name in names:
                if name in params and params[name] not in (None, ""):
                    return params[name]
            return default

        def get_bool(*names, default=None):
            raw = get(*names)
            if raw is None:
                return default
            if isinstance(raw, bool):
                return raw
            return str(raw).lower() in {"1", "true", "yes"}

        def get_int(*names, default=None):
            raw = get(*names)
            if raw in (None, ""):
                return default
            try:
                return int(raw)
            except (TypeError, ValueError):
                return default

    # Hide unapproved employer portal posts (draft/pending/etc.).
    qs = candidate_visible_jobs_qs(qs)
    search = get("search", "keywords")
    if search:
        qs = qs.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
            | Q(company__icontains=search)
            | Q(company_ref__name__icontains=search)
            | Q(skills__icontains=search)
            | Q(location__icontains=search)
            | Q(state__icontains=search)
        )
    company = get("company", "company_name")
    if company:
        qs = qs.filter(
            Q(company__icontains=str(company)) | Q(company_ref__name__icontains=str(company))
        )
    state = get("state", "states")
    if state:
        values = state if isinstance(state, list) else str(state).split(",")
        state_q = Q()
        for value in values:
            value = str(value).strip()
            if value:
                state_q |= Q(state__icontains=value)
        if state_q:
            qs = qs.filter(state_q)
    platform = get("platform", "platforms", "source", "source_code")
    if platform:
        values = platform if isinstance(platform, list) else str(platform).split(",")
        qs = qs.filter(platform__in=[str(v).strip() for v in values if str(v).strip()])
    skill = get("skill", "skills")
    if skill:
        values = skill if isinstance(skill, list) else str(skill).split(",")
        skill_q = Q()
        for value in values:
            value = str(value).strip()
            if value:
                skill_q |= Q(skills__icontains=value)
        if skill_q:
            qs = qs.filter(skill_q)
    e_verified = get("e_verified", "eVerified", "everify")
    if e_verified:
        qs = qs.filter(e_verified__iexact=str(e_verified))
    work_mode = get("work_mode", "work_model", "workModels")
    if work_mode:
        # Approximate remote/hybrid/onsite from location/state text.
        values = work_mode if isinstance(work_mode, list) else str(work_mode).split(",")
        mode_q = Q()
        for value in values:
            token = str(value).strip().lower()
            if token in {"remote", "REMOTE"}:
                mode_q |= Q(state__icontains="remote") | Q(location__icontains="remote")
            elif token in {"hybrid", "HYBRID"}:
                mode_q |= Q(location__icontains="hybrid")
            elif token in {"onsite", "on-site", "ONSITE"}:
                mode_q |= ~Q(location__icontains="remote")
        if mode_q:
            qs = qs.filter(mode_q)
    country = get("country", "country_id")
    if country:
        qs = qs.filter(Q(location__icontains=str(country)) | Q(state__icontains=str(country)))
    h1b = get_bool("h1b")
    if h1b is True:
        qs = qs.filter(e_verified__iexact="yes")
    posted_within = get("posted_within", "postedWithin")
    if posted_within:
        raw = str(posted_within).lower()
        delta = None
        if raw.endswith("d"):
            delta = timedelta(days=int(raw[:-1] or 0))
        elif raw.endswith("h"):
            delta = timedelta(hours=int(raw[:-1] or 0))
        if delta:
            qs = qs.filter(posted_at__gte=timezone.now() - delta)
    max_days = get_int("days_ago", "max_days_ago", "daysAgo")
    if max_days is not None:
        qs = qs.filter(Q(days_ago__isnull=True) | Q(days_ago__lte=max_days))
    sort = get("sort") or "newest"
    if sort == "oldest":
        qs = qs.order_by("posted_at")
    else:
        qs = qs.order_by("-posted_at", "-created_at")
    return qs


def recommended_jobs_for(user):
    qs = candidate_visible_jobs_qs(Job.objects.select_related("company_ref"))
    prefs = getattr(user, "preferences", None)
    if prefs is None:
        return qs.order_by("-posted_at")
    filters = Q()
    work_models = list(prefs.work_models.values_list("code", flat=True))
    for code in work_models:
        if str(code).upper() == "REMOTE":
            filters |= Q(state__icontains="remote") | Q(location__icontains="remote")
        elif str(code).upper() == "HYBRID":
            filters |= Q(location__icontains="hybrid")
    locations = list(prefs.preferred_locations.values_list("name", flat=True))
    for name in locations:
        filters |= Q(location__icontains=name) | Q(state__icontains=name)
    if prefs.needs_sponsorship:
        filters |= Q(e_verified__iexact="yes")
    if filters:
        qs = qs.filter(filters)
    return qs.distinct().order_by("-posted_at")
