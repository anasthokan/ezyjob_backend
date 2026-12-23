from django.conf import settings
from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class AutofillProfile(TimeStampedModel, PublicIdModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="autofill_profile",
    )
    data = models.JSONField(default=dict, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=120, blank=True)
    region = models.CharField(max_length=120, blank=True)
    postal_code = models.CharField(max_length=32, blank=True)
    country = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "autofill_profiles"


class CustomAnswer(TimeStampedModel, PublicIdModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="custom_answers",
    )
    question = models.CharField(max_length=500)
    keywords = models.TextField(blank=True)
    answer = models.TextField()
    category = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "autofill_custom_answers"
        ordering = ["category", "question"]
