from django.contrib import admin

from apps.jobs.models import Company, Job, SavedSearch

admin.site.register(Company)
admin.site.register(Job)
admin.site.register(SavedSearch)
