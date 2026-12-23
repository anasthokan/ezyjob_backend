from django.contrib import admin

from apps.ezyai.models import EzyAIPreference, EzyAISession

admin.site.register(EzyAISession)
admin.site.register(EzyAIPreference)
