from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.profiles.models import Onboarding, Profile, ProfilePreferences

User = get_user_model()


@receiver(post_save, sender=User)
def create_user_profile_records(sender, instance, created, **kwargs):  # noqa: ARG001
    if not created:
        return
    Profile.objects.get_or_create(user=instance)
    ProfilePreferences.objects.get_or_create(user=instance)
    Onboarding.objects.get_or_create(user=instance)
