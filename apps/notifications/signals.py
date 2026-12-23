from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.notifications.models import NotificationPreference

DEFAULT_TYPES = {
    "INTERVIEW": True,
    "JOB_MATCH": True,
    "APPLICATION": True,
    "OFFER": True,
    "DOCUMENT": True,
    "REMINDER": True,
    "SYSTEM": True,
}

User = get_user_model()


@receiver(post_save, sender=User)
def create_notification_preference(sender, instance, created, **kwargs):  # noqa: ARG001
    if created:
        NotificationPreference.objects.get_or_create(
            user=instance, defaults={"types": DEFAULT_TYPES}
        )
