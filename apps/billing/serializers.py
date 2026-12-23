from rest_framework import serializers

from apps.billing.models import Invoice, Payment, Subscription, SubscriptionPlan


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = (
            "public_id",
            "code",
            "name",
            "price_cents",
            "currency",
            "interval",
            "features",
            "is_active",
        )


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = SubscriptionPlanSerializer(read_only=True)
    plan_id = serializers.UUIDField(source="plan.public_id", read_only=True)

    class Meta:
        model = Subscription
        fields = (
            "public_id",
            "plan_id",
            "plan",
            "status",
            "paypal_subscription_id",
            "current_period_start",
            "current_period_end",
            "cancelled_at",
            "created_at",
        )


class CheckoutSerializer(serializers.Serializer):
    plan_id = serializers.UUIDField(required=False)
    plan_code = serializers.CharField(required=False)
    promo_code = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if not attrs.get("plan_id") and not attrs.get("plan_code"):
            raise serializers.ValidationError("plan_id or plan_code is required.")
        return attrs


class PromoValidateSerializer(serializers.Serializer):
    code = serializers.CharField()
    plan_id = serializers.UUIDField(required=False)
    plan_code = serializers.CharField(required=False)


class PromoApplySerializer(serializers.Serializer):
    code = serializers.CharField()
    plan_id = serializers.UUIDField(required=False)
    plan_code = serializers.CharField(required=False)


class PayPalCreateSubscriptionSerializer(serializers.Serializer):
    plan_id = serializers.UUIDField(required=False)
    plan_code = serializers.CharField(required=False)
    promo_code = serializers.CharField(required=False, allow_blank=True)


class PayPalCaptureSerializer(serializers.Serializer):
    payment_id = serializers.UUIDField(required=False)
    provider_ref = serializers.CharField(required=False, allow_blank=True)


class InvoiceSerializer(serializers.ModelSerializer):
    subscription_id = serializers.UUIDField(
        source="subscription.public_id", read_only=True, allow_null=True
    )

    class Meta:
        model = Invoice
        fields = (
            "public_id",
            "subscription_id",
            "amount_cents",
            "currency",
            "status",
            "paypal_payment_id",
            "invoice_number",
            "paid_at",
            "meta",
            "created_at",
        )


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = (
            "public_id",
            "amount_cents",
            "currency",
            "provider",
            "provider_ref",
            "status",
            "created_at",
        )
