from django.apps import AppConfig


class AutofillConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.autofill"
    label = "autofill"
    verbose_name = "Autofill"
