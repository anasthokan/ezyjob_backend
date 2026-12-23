from django.contrib import admin

from apps.billing.models import Invoice, Payment, PromoCode, PromoRedemption, Subscription, SubscriptionPlan

admin.site.register(SubscriptionPlan)
admin.site.register(Subscription)
admin.site.register(Invoice)
admin.site.register(PromoCode)
admin.site.register(PromoRedemption)
admin.site.register(Payment)
