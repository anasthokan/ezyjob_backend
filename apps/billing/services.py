from __future__ import annotations

import uuid
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.utils import timezone

from apps.billing.models import (
    Invoice,
    InvoiceStatus,
    Payment,
    PaymentStatus,
    PromoCode,
    PromoRedemption,
    Subscription,
    SubscriptionPlan,
    SubscriptionStatus,
)
from apps.core.exceptions import ConflictError, NotFoundError


def paypal_configured() -> bool:
    return bool(settings.PAYPAL_CLIENT_ID and settings.PAYPAL_CLIENT_SECRET)


def _invoice_number() -> str:
    return f"INV-{timezone.now():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"


def get_plan_by_code(code: str) -> SubscriptionPlan:
    plan = SubscriptionPlan.objects.filter(code__iexact=code, is_active=True).first()
    if plan is None:
        raise NotFoundError("Subscription plan not found.")
    return plan


def get_plan_by_public_id(public_id) -> SubscriptionPlan:
    plan = SubscriptionPlan.objects.filter(public_id=public_id, is_active=True).first()
    if plan is None:
        raise NotFoundError("Subscription plan not found.")
    return plan


def current_subscription(user) -> Subscription | None:
    return (
        Subscription.objects.filter(
            user=user,
            status__in=[
                SubscriptionStatus.ACTIVE,
                SubscriptionStatus.TRIALING,
                SubscriptionStatus.PAST_DUE,
            ],
        )
        .select_related("plan")
        .order_by("-created_at")
        .first()
    )


def checkout_subscription(*, user, plan: SubscriptionPlan, promo_code: str | None = None) -> dict:
    existing = current_subscription(user)
    if existing and existing.plan_id == plan.id and existing.status == SubscriptionStatus.ACTIVE:
        raise ConflictError("You already have an active subscription for this plan.")

    totals = calculate_totals(plan=plan, promo_code=promo_code, user=user)
    subscription = Subscription.objects.create(
        user=user,
        plan=plan,
        status=SubscriptionStatus.TRIALING if plan.price_cents == 0 else SubscriptionStatus.PAST_DUE,
        current_period_start=timezone.now(),
        current_period_end=timezone.now() + timedelta(days=30 if plan.interval == "month" else 365),
    )
    if promo_code:
        promo = validate_promo_code(promo_code, plan=plan)
        PromoRedemption.objects.get_or_create(user=user, promo=promo, defaults={"subscription": subscription})
        promo.redemption_count += 1
        promo.save(update_fields=["redemption_count", "updated_at"])

    payment = Payment.objects.create(
        user=user,
        amount_cents=totals["total"],
        currency=plan.currency,
        status=PaymentStatus.PENDING,
        provider_ref=f"mock-{uuid.uuid4().hex}",
        raw={"plan_code": plan.code, "promo_code": promo_code or ""},
    )

    if plan.price_cents == 0:
        subscription.status = SubscriptionStatus.ACTIVE
        subscription.save(update_fields=["status", "updated_at"])
        payment.status = PaymentStatus.COMPLETED
        payment.save(update_fields=["status", "updated_at"])
        Invoice.objects.create(
            user=user,
            subscription=subscription,
            amount_cents=0,
            currency=plan.currency,
            status=InvoiceStatus.PAID,
            invoice_number=_invoice_number(),
            paid_at=timezone.now(),
            meta=totals,
        )
        return {
            "subscription_id": str(subscription.public_id),
            "payment_id": str(payment.public_id),
            "checkout": {"mode": "free", "approve_url": None},
            "totals": totals,
        }

    approve_url = None
    mode = "mock"
    if paypal_configured():
        mode = "paypal"
        approve_url = f"https://www.{settings.PAYPAL_MODE}.paypal.com/checkoutnow?token={payment.provider_ref}"
    else:
        approve_url = f"/api/v1/payments/paypal/capture/?payment_id={payment.public_id}&mock=1"

    return {
        "subscription_id": str(subscription.public_id),
        "payment_id": str(payment.public_id),
        "checkout": {"mode": mode, "approve_url": approve_url, "provider_ref": payment.provider_ref},
        "totals": totals,
    }


def validate_promo_code(code: str, *, plan: SubscriptionPlan | None = None) -> PromoCode:
    promo = PromoCode.objects.filter(code__iexact=code.strip(), is_active=True).first()
    if promo is None:
        raise NotFoundError("Promo code not found.")
    now = timezone.now()
    if promo.valid_from and promo.valid_from > now:
        raise ConflictError("Promo code is not yet valid.")
    if promo.valid_until and promo.valid_until < now:
        raise ConflictError("Promo code has expired.")
    if promo.max_redemptions is not None and promo.redemption_count >= promo.max_redemptions:
        raise ConflictError("Promo code has reached its redemption limit.")
    if plan and promo.applicable_plan_ids:
        allowed = {str(item) for item in promo.applicable_plan_ids}
        if str(plan.public_id) not in allowed and plan.code not in allowed:
            raise ConflictError("Promo code is not valid for this plan.")
    return promo


def calculate_totals(
    *,
    plan: SubscriptionPlan,
    promo_code: str | None = None,
    user=None,
) -> dict:
    subtotal = plan.price_cents
    discount = 0
    if promo_code:
        promo = validate_promo_code(promo_code, plan=plan)
        if user and PromoRedemption.objects.filter(user=user, promo=promo).exists():
            raise ConflictError("Promo code has already been redeemed.")
        if promo.percent_off:
            discount = int(
                (Decimal(subtotal) * Decimal(promo.percent_off) / Decimal(100)).quantize(
                    Decimal("1"), rounding=ROUND_HALF_UP
                )
            )
        elif promo.amount_off_cents:
            discount = min(subtotal, promo.amount_off_cents)
    taxable = max(subtotal - discount, 0)
    tax = int((Decimal(taxable) * Decimal("0.08")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    total = taxable + tax
    return {
        "subtotal": subtotal,
        "discount": discount,
        "tax": tax,
        "total": total,
        "currency": plan.currency,
    }


def cancel_subscription(user) -> Subscription:
    subscription = current_subscription(user)
    if subscription is None:
        raise NotFoundError("No active subscription found.")
    subscription.status = SubscriptionStatus.CANCELLED
    subscription.cancelled_at = timezone.now()
    subscription.save(update_fields=["status", "cancelled_at", "updated_at"])
    return subscription


def reactivate_subscription(user) -> Subscription:
    subscription = (
        Subscription.objects.filter(user=user, status=SubscriptionStatus.CANCELLED)
        .select_related("plan")
        .order_by("-created_at")
        .first()
    )
    if subscription is None:
        raise NotFoundError("No cancelled subscription found.")
    subscription.status = SubscriptionStatus.ACTIVE
    subscription.cancelled_at = None
    subscription.current_period_start = timezone.now()
    subscription.current_period_end = timezone.now() + timedelta(days=30)
    subscription.save(
        update_fields=[
            "status",
            "cancelled_at",
            "current_period_start",
            "current_period_end",
            "updated_at",
        ]
    )
    return subscription


def capture_paypal_payment(*, user, payment_id, provider_ref: str | None = None) -> Payment:
    payment = Payment.objects.filter(user=user, public_id=payment_id).first()
    if payment is None:
        raise NotFoundError("Payment not found.")
    if payment.status == PaymentStatus.COMPLETED:
        return payment
    payment.status = PaymentStatus.COMPLETED
    if provider_ref:
        payment.provider_ref = provider_ref
    payment.raw = {**payment.raw, "captured_at": timezone.now().isoformat()}
    payment.save(update_fields=["status", "provider_ref", "raw", "updated_at"])

    subscription = (
        Subscription.objects.filter(user=user).order_by("-created_at").select_related("plan").first()
    )
    if subscription:
        subscription.status = SubscriptionStatus.ACTIVE
        subscription.paypal_subscription_id = provider_ref or payment.provider_ref
        subscription.save(update_fields=["status", "paypal_subscription_id", "updated_at"])
        Invoice.objects.create(
            user=user,
            subscription=subscription,
            amount_cents=payment.amount_cents,
            currency=payment.currency,
            status=InvoiceStatus.PAID,
            paypal_payment_id=payment.provider_ref,
            invoice_number=_invoice_number(),
            paid_at=timezone.now(),
        )
    return payment


def process_paypal_webhook(event_type: str, payload: dict) -> dict:
    resource = payload.get("resource") or {}
    ref = resource.get("id") or payload.get("id") or ""
    subscription = Subscription.objects.filter(paypal_subscription_id=ref).first()
    payment = Payment.objects.filter(provider_ref=ref).first()

    normalized = event_type.upper().replace(".", "_")
    if normalized.endswith("ACTIVATED") or normalized.endswith("COMPLETED"):
        if subscription:
            subscription.status = SubscriptionStatus.ACTIVE
            subscription.save(update_fields=["status", "updated_at"])
        if payment:
            payment.status = PaymentStatus.COMPLETED
            payment.raw = payload
            payment.save(update_fields=["status", "raw", "updated_at"])
    elif normalized.endswith("CANCELLED"):
        if subscription:
            subscription.status = SubscriptionStatus.CANCELLED
            subscription.cancelled_at = timezone.now()
            subscription.save(update_fields=["status", "cancelled_at", "updated_at"])
    elif normalized.endswith("FAILED"):
        if payment:
            payment.status = PaymentStatus.FAILED
            payment.raw = payload
            payment.save(update_fields=["status", "raw", "updated_at"])
    elif normalized.endswith("SUSPENDED"):
        if subscription:
            subscription.status = SubscriptionStatus.SUSPENDED
            subscription.save(update_fields=["status", "updated_at"])
    elif normalized.endswith("EXPIRED"):
        if subscription:
            subscription.status = SubscriptionStatus.EXPIRED
            subscription.save(update_fields=["status", "updated_at"])

    return {"handled": True, "event_type": event_type, "reference": ref}
