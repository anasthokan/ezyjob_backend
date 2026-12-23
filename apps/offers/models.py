from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class Offer(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="offers"
    )
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="offers",
    )
    company_name = models.CharField(max_length=255)
    role = models.CharField(max_length=255)
    currency = models.CharField(max_length=3, default="USD")
    base_salary = models.PositiveIntegerField(default=0)
    offer_date = models.DateField(null=True, blank=True)
    expiration_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, default="RECEIVED")

    class Meta:
        db_table = "offers"
        ordering = ["-created_at"]

    @property
    def total_compensation(self) -> int:
        extra = sum(component.amount for component in self.components.all())
        return self.base_salary + extra


class OfferComponent(TimeStampedModel, PublicIdModel):
    offer = models.ForeignKey(Offer, on_delete=models.CASCADE, related_name="components")
    type = models.CharField(max_length=40)
    amount = models.PositiveIntegerField(default=0)
    currency = models.CharField(max_length=3, default="USD")
    period = models.CharField(max_length=20, default="ANNUAL")
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "offer_components"
