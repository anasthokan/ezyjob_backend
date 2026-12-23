from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.billing.models import Invoice, Payment
from apps.billing.serializers import (
    CheckoutSerializer,
    InvoiceSerializer,
    PayPalCaptureSerializer,
    PayPalCreateSubscriptionSerializer,
    PaymentSerializer,
    PromoApplySerializer,
    PromoValidateSerializer,
    SubscriptionPlanSerializer,
    SubscriptionSerializer,
)
from apps.billing.services import (
    calculate_totals,
    cancel_subscription,
    capture_paypal_payment,
    checkout_subscription,
    current_subscription,
    get_plan_by_code,
    get_plan_by_public_id,
    process_paypal_webhook,
    reactivate_subscription,
    validate_promo_code,
)
from apps.core.exceptions import NotFoundError
from apps.core.responses import created_response, success_response


def _resolve_plan(data: dict):
    if data.get("plan_id"):
        return get_plan_by_public_id(data["plan_id"])
    return get_plan_by_code(data["plan_code"])


class SubscriptionPlanListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"])
    def get(self, request):
        from apps.billing.models import SubscriptionPlan

        plans = SubscriptionPlan.objects.filter(is_active=True)
        return success_response(
            data=SubscriptionPlanSerializer(plans, many=True).data,
            message="Subscription plans retrieved successfully.",
        )


class CurrentSubscriptionView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"])
    def get(self, request):
        subscription = current_subscription(request.user)
        if subscription is None:
            return success_response(data=None, message="No active subscription.")
        return success_response(
            data=SubscriptionSerializer(subscription).data,
            message="Current subscription retrieved successfully.",
        )


class SubscriptionCheckoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"], request=CheckoutSerializer)
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = _resolve_plan(serializer.validated_data)
        payload = checkout_subscription(
            user=request.user,
            plan=plan,
            promo_code=serializer.validated_data.get("promo_code") or None,
        )
        return created_response(data=payload, message="Checkout session created.")


class SubscriptionCancelView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"])
    def post(self, request):
        subscription = cancel_subscription(request.user)
        return success_response(
            data=SubscriptionSerializer(subscription).data,
            message="Subscription cancelled successfully.",
        )


class SubscriptionReactivateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"])
    def post(self, request):
        subscription = reactivate_subscription(request.user)
        return success_response(
            data=SubscriptionSerializer(subscription).data,
            message="Subscription reactivated successfully.",
        )


class InvoiceListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"])
    def get(self, request):
        invoices = Invoice.objects.filter(user=request.user).select_related("subscription")
        return success_response(
            data=InvoiceSerializer(invoices, many=True).data,
            message="Invoices retrieved successfully.",
        )


class InvoiceDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"])
    def get(self, request, public_id):
        invoice = Invoice.objects.filter(user=request.user, public_id=public_id).first()
        if invoice is None:
            raise NotFoundError("Invoice not found.")
        return success_response(
            data=InvoiceSerializer(invoice).data,
            message="Invoice retrieved successfully.",
        )


class PaymentMethodView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"])
    def get(self, request):
        subscription = current_subscription(request.user)
        return success_response(
            data={
                "provider": "paypal",
                "paypal_subscription_id": subscription.paypal_subscription_id if subscription else "",
                "configured": bool(subscription and subscription.paypal_subscription_id),
            },
            message="Payment method retrieved successfully.",
        )


class PayPalCreateSubscriptionView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"], request=PayPalCreateSubscriptionSerializer)
    def post(self, request):
        serializer = PayPalCreateSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = _resolve_plan(serializer.validated_data)
        payload = checkout_subscription(
            user=request.user,
            plan=plan,
            promo_code=serializer.validated_data.get("promo_code") or None,
        )
        return created_response(data=payload, message="PayPal subscription checkout created.")


class PayPalCaptureView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"], request=PayPalCaptureSerializer)
    def post(self, request):
        serializer = PayPalCaptureSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment_id = serializer.validated_data.get("payment_id")
        if payment_id is None and request.query_params.get("payment_id"):
            payment_id = request.query_params.get("payment_id")
        if payment_id is None:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"payment_id": "This field is required."})
        payment = capture_paypal_payment(
            user=request.user,
            payment_id=payment_id,
            provider_ref=serializer.validated_data.get("provider_ref") or None,
        )
        return success_response(
            data=PaymentSerializer(payment).data,
            message="Payment captured successfully.",
        )


class PayPalWebhookView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Billing"], auth=[])
    def post(self, request):
        event_type = request.data.get("event_type") or request.data.get("eventType") or ""
        result = process_paypal_webhook(event_type, request.data)
        return success_response(data=result, message="Webhook processed.")


class PaymentStatusView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"])
    def get(self, request, public_id):
        payment = Payment.objects.filter(user=request.user, public_id=public_id).first()
        if payment is None:
            raise NotFoundError("Payment not found.")
        return success_response(
            data=PaymentSerializer(payment).data,
            message="Payment status retrieved successfully.",
        )


class PromoValidateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"], request=PromoValidateSerializer)
    def post(self, request):
        serializer = PromoValidateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = None
        data = serializer.validated_data
        if data.get("plan_id") or data.get("plan_code"):
            plan = _resolve_plan(data)
        promo = validate_promo_code(data["code"], plan=plan)
        return success_response(
            data={
                "code": promo.code,
                "percent_off": promo.percent_off,
                "amount_off_cents": promo.amount_off_cents,
                "currency": promo.currency,
            },
            message="Promo code is valid.",
        )


class PromoApplyView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Billing"], request=PromoApplySerializer)
    def post(self, request):
        serializer = PromoApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        plan = _resolve_plan(data)
        totals = calculate_totals(
            plan=plan,
            promo_code=data["code"],
            user=request.user,
        )
        return success_response(data=totals, message="Promotion applied.")
