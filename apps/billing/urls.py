from apps.billing.views import (
    CurrentSubscriptionView,
    InvoiceDetailView,
    InvoiceListView,
    PaymentMethodView,
    PaymentStatusView,
    PayPalCaptureView,
    PayPalCreateSubscriptionView,
    PayPalWebhookView,
    PromoApplyView,
    PromoValidateView,
    SubscriptionCancelView,
    SubscriptionCheckoutView,
    SubscriptionPlanListView,
    SubscriptionReactivateView,
)
from apps.core.api.routing import slash_path

subscription_urlpatterns = [
    *slash_path("plans", SubscriptionPlanListView.as_view(), name="subscription-plans"),
    *slash_path("current", CurrentSubscriptionView.as_view(), name="subscription-current"),
    *slash_path("checkout", SubscriptionCheckoutView.as_view(), name="subscription-checkout"),
    *slash_path("cancel", SubscriptionCancelView.as_view(), name="subscription-cancel"),
    *slash_path("reactivate", SubscriptionReactivateView.as_view(), name="subscription-reactivate"),
    *slash_path("invoices", InvoiceListView.as_view(), name="subscription-invoices"),
    *slash_path(
        "invoices/<uuid:public_id>",
        InvoiceDetailView.as_view(),
        name="subscription-invoice-detail",
    ),
    *slash_path("payment-method", PaymentMethodView.as_view(), name="subscription-payment-method"),
]

payment_urlpatterns = [
    *slash_path(
        "paypal/create-subscription",
        PayPalCreateSubscriptionView.as_view(),
        name="paypal-create-subscription",
    ),
    *slash_path("paypal/capture", PayPalCaptureView.as_view(), name="paypal-capture"),
    *slash_path("<uuid:public_id>/status", PaymentStatusView.as_view(), name="payment-status"),
]

webhook_urlpatterns = [
    *slash_path("paypal", PayPalWebhookView.as_view(), name="paypal-webhook"),
]

promotion_urlpatterns = [
    *slash_path("validate", PromoValidateView.as_view(), name="promotion-validate"),
    *slash_path("apply", PromoApplyView.as_view(), name="promotion-apply"),
]

urlpatterns = [
    *subscription_urlpatterns,
    *payment_urlpatterns,
    *webhook_urlpatterns,
    *promotion_urlpatterns,
]
