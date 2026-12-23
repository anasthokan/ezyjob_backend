from django.contrib import admin

from apps.lookups.models import (
    Country,
    ExperienceLevel,
    JobType,
    Region,
    Skill,
    TargetRole,
    WorkAuthorization,
    WorkModel,
)


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "iso_code", "is_active")
    search_fields = ("name", "code", "iso_code")


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "country", "is_active")
    list_filter = ("country",)


admin.site.register(Skill)
admin.site.register(WorkModel)
admin.site.register(JobType)
admin.site.register(ExperienceLevel)
admin.site.register(WorkAuthorization)
admin.site.register(TargetRole)
