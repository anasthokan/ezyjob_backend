from django.contrib import admin

from apps.autofill.models import AutofillProfile, CustomAnswer

admin.site.register(AutofillProfile)
admin.site.register(CustomAnswer)
