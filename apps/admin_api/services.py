from __future__ import annotations

from urllib.parse import urlparse

from django.db.models import Count, Q
from django.utils import timezone

from apps.accounts.models import AccountModerationStatus, User, UserRole
from apps.applications.models import Application
from apps.audit.services import log_event
from apps.billing.models import PromoCode, Subscription, SubscriptionStatus
from apps.employers.models import (
    CompanyProfile,
    EmployerAccountStatus,
    EmployerJobStatus,
    EmployerVerificationStatus,
)
from apps.jobs.models import Job, JobBookmark
from apps.jobs.portal import portal_jobs_qs


def domain_from_website(website: str) -> str:
    if not website:
        return ""
    raw = website.strip()
    if "://" not in raw:
        raw = f"https://{raw}"
    host = urlparse(raw).netloc or ""
    return host.lower().removeprefix("www.")


def initials_for(name: str) -> str:
    parts = [p for p in (name or "").split() if p]
    if not parts:
        return "??"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return f"{parts[0][0]}{parts[-1][0]}".upper()


def avatar_bg_for(seed: str) -> str:
    palette = [
        "#2563eb",
        "#7c3aed",
        "#059669",
        "#d97706",
        "#db2777",
        "#dc2626",
        "#0284c7",
        "#8b5cf6",
        "#10b981",
        "#ec4899",
        "#64748b",
        "#f59e0b",
    ]
    total = sum(ord(ch) for ch in (seed or "x"))
    return palette[total % len(palette)]


def candidate_plan(user: User) -> str:
    active = (
        Subscription.objects.filter(
            user=user,
            status__in=[SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING],
        )
        .select_related("plan")
        .first()
    )
    if active and active.plan and "pro" in (active.plan.code or "").lower():
        return "pro"
    if active and active.plan and active.plan.price_cents > 0:
        return "pro"
    return "free"


def format_display_date(value) -> str:
    if value is None:
        return ""
    local = timezone.localtime(value) if timezone.is_aware(value) else value
    return local.strftime("%b %d, %Y")


def format_display_datetime(value) -> str:
    if value is None:
        return ""
    local = timezone.localtime(value) if timezone.is_aware(value) else value
    return local.strftime("%b %d, %Y %I:%M %p")


def salary_text(job: Job) -> str:
    if job.salary_min and job.salary_max:
        return f"${job.salary_min:,} - ${job.salary_max:,} / yr"
    if job.salary_min:
        return f"${job.salary_min:,}+ / yr"
    if job.salary_max:
        return f"Up to ${job.salary_max:,} / yr"
    return ""


def visa_text(job: Job) -> str:
    if job.h1b_available:
        return "Visa Sponsorship Available"
    return "No Sponsorship"


def admin_job_status(job: Job) -> str:
    if job.status == EmployerJobStatus.PENDING_APPROVAL:
        return "pending_approval"
    if job.status == EmployerJobStatus.REJECTED:
        return "rejected"
    if job.status == EmployerJobStatus.ACTIVE:
        return "approved"
    if job.status == EmployerJobStatus.PAUSED:
        return "paused"
    return job.status


def audit(
    request,
    *,
    action: str,
    resource_type: str,
    resource_id: str = "",
    meta: dict | None = None,
    result: str = "Success",
):
    payload = dict(meta or {})
    payload.setdefault("result", result)
    log_event(
        request=request,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        meta=payload,
    )


def dashboard_metrics() -> dict:
    jobs = portal_jobs_qs()
    companies = CompanyProfile.objects.all()
    candidates = User.objects.filter(role=UserRole.CANDIDATE)
    paid_subs = Subscription.objects.filter(
        status__in=[SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING],
        plan__price_cents__gt=0,
    )
    mrr_cents = 0
    for sub in paid_subs.select_related("plan"):
        price = sub.plan.price_cents or 0
        if sub.plan.interval == "year":
            price = price // 12
        mrr_cents += price
    return {
        "pending_jobs": jobs.filter(status=EmployerJobStatus.PENDING_APPROVAL).count(),
        "live_jobs": jobs.filter(status=EmployerJobStatus.ACTIVE).count(),
        "total_candidates": candidates.count(),
        "pro_subscriptions": paid_subs.count(),
        "verified_employers": companies.filter(
            verification_status=EmployerVerificationStatus.VERIFIED
        ).count(),
        "enterprise_portals": companies.filter(tier="enterprise").count(),
        "mrr": round(mrr_cents / 100, 2),
        "arr": round((mrr_cents * 12) / 100, 2),
    }


def candidate_pipeline(user: User) -> dict:
    apps = Application.objects.filter(user=user)
    return {
        "saved": JobBookmark.objects.filter(user=user).count(),
        "applied": apps.filter(status_code__icontains="appl").count() or apps.count(),
        "interviewing": apps.filter(status_code__icontains="interview").count(),
        "offers": apps.filter(status_code__icontains="offer").count(),
        "rejected": apps.filter(status_code__icontains="reject").count(),
    }


def annotate_active_jobs(qs):
    return qs.annotate(
        active_jobs_count=Count(
            "job_posts",
            filter=Q(job_posts__status=EmployerJobStatus.ACTIVE),
            distinct=True,
        )
    )


def ensure_company_domain(company: CompanyProfile) -> CompanyProfile:
    if not company.domain and company.website:
        company.domain = domain_from_website(company.website)
        company.save(update_fields=["domain", "updated_at"])
    return company


def set_moderation(user: User, status: str) -> User:
    user.moderation_status = status
    user.is_active = status != AccountModerationStatus.SUSPENDED
    user.save(update_fields=["moderation_status", "is_active"])
    return user


def suspend_employer(company: CompanyProfile) -> CompanyProfile:
    company.account_status = EmployerAccountStatus.SUSPENDED
    company.save(update_fields=["account_status", "updated_at"])
    user = company.user
    user.is_active = False
    user.moderation_status = AccountModerationStatus.SUSPENDED
    user.save(update_fields=["is_active", "moderation_status"])
    portal_jobs_qs().filter(
        employer_company=company, status=EmployerJobStatus.ACTIVE
    ).update(status=EmployerJobStatus.PAUSED, is_active=False)
    return company


def reactivate_employer(company: CompanyProfile) -> CompanyProfile:
    verified = company.verification_status == EmployerVerificationStatus.VERIFIED
    company.account_status = (
        EmployerAccountStatus.ACTIVE if verified else EmployerAccountStatus.PENDING
    )
    company.save(update_fields=["account_status", "updated_at"])
    user = company.user
    user.is_active = True
    user.moderation_status = AccountModerationStatus.ACTIVE
    user.save(update_fields=["is_active", "moderation_status"])
    return company


def verify_employer(company: CompanyProfile) -> CompanyProfile:
    company.verification_status = EmployerVerificationStatus.VERIFIED
    company.account_status = EmployerAccountStatus.ACTIVE
    company.save(update_fields=["verification_status", "account_status", "updated_at"])
    user = company.user
    if not user.is_active:
        user.is_active = True
        user.moderation_status = AccountModerationStatus.ACTIVE
        user.save(update_fields=["is_active", "moderation_status"])
    return company


def create_promo(
    *,
    code: str,
    label: str,
    promo_type: str,
    val: int,
    limit: int | None,
    expiry: str | None,
    plan: str = "all",
) -> PromoCode:
    percent_off = val if promo_type == "percent" else None
    amount_off_cents = (val * 100) if promo_type == "fixed" else None
    valid_until = None
    if expiry:
        from datetime import datetime

        from django.utils.dateparse import parse_date

        parsed = parse_date(expiry)
        if parsed is not None:
            valid_until = timezone.make_aware(
                datetime.combine(parsed, datetime.max.time().replace(microsecond=0))
            )
    return PromoCode.objects.create(
        code=code.strip().upper(),
        label=label,
        percent_off=percent_off,
        amount_off_cents=amount_off_cents,
        max_redemptions=limit,
        valid_until=valid_until,
        is_active=True,
        applicable_plan_ids=[] if plan in ("", "all") else [plan],
    )
