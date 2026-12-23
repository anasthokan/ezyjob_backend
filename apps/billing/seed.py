from apps.billing.models import PlanInterval, SubscriptionPlan


def seed_subscription_plans() -> None:
    SubscriptionPlan.objects.update_or_create(
        code="FREE",
        defaults={
            "name": "Free",
            "price_cents": 0,
            "currency": "USD",
            "interval": PlanInterval.MONTH,
            "features": {
                "job_applications_per_month": 25,
                "saved_searches": 3,
                "ai_resume_checks": 2,
            },
            "is_active": True,
        },
    )
    SubscriptionPlan.objects.update_or_create(
        code="PRO",
        defaults={
            "name": "Pro",
            "price_cents": 14900,
            "currency": "USD",
            "interval": PlanInterval.MONTH,
            "features": {
                "job_applications_per_month": "unlimited",
                "saved_searches": "unlimited",
                "ai_resume_checks": "unlimited",
                "priority_support": True,
            },
            "is_active": True,
        },
    )
