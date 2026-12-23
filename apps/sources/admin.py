from django.contrib import admin

from apps.sources.models import JobSource


@admin.register(JobSource)
class JobSourceAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "integration_type",
        "status",
        "health_status",
        "jobs_ingested_per_day",
        "last_synced_at",
    )
    list_filter = ("status", "integration_type", "health_status")
    search_fields = ("name", "code", "host_label")
    readonly_fields = ("public_id", "created_at", "updated_at")
