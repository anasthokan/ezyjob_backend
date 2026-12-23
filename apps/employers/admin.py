from django.contrib import admin

from apps.employers.models import CompanyProfile, EmployerProfile, JobApplicant

admin.site.register(EmployerProfile)
admin.site.register(CompanyProfile)
admin.site.register(JobApplicant)
