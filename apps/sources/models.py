from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class IntegrationType(models.TextChoices):
    NATIVE_API = "native_api", "Native API"
    BROWSER_SWARM = "browser_swarm", "Browser Swarm"
    MULTI_NODE = "multi_node", "Multi-Node"
    RSS_WEB_CLIP = "rss_web_clip", "RSS & Web Clip"


class SourceStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    INACTIVE = "inactive", "Inactive"


class SourceHealth(models.TextChoices):
    HEALTHY = "healthy", "Healthy"
    DEGRADING = "degrading", "Degrading"


class JobSource(TimeStampedModel, PublicIdModel):
    """Admin-managed job ingestion source shown on the Sources console."""

    name = models.CharField(max_length=255)
    code = models.SlugField(max_length=64, unique=True)
    host_label = models.CharField(
        max_length=255,
        blank=True,
        help_text="Secondary line under the source name, such as greenhouse.io API v2.",
    )
    integration_type = models.CharField(
        max_length=32,
        choices=IntegrationType.choices,
        db_index=True,
    )
    status = models.CharField(
        max_length=16,
        choices=SourceStatus.choices,
        default=SourceStatus.ACTIVE,
        db_index=True,
    )
    health_status = models.CharField(
        max_length=16,
        choices=SourceHealth.choices,
        default=SourceHealth.HEALTHY,
        db_index=True,
    )
    endpoint_url = models.URLField(max_length=500, blank=True)
    notes = models.TextField(blank=True)
    jobs_ingested_per_day = models.PositiveIntegerField(default=0)
    duplicate_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    last_synced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "job_sources"
        ordering = ["name"]
        indexes = [
            models.Index(
                fields=["status", "integration_type"],
                name="job_src_status_type_idx",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    @property
    def is_active(self) -> bool:
        return self.status == SourceStatus.ACTIVE
