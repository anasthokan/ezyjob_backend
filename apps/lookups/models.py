from django.db import models

from apps.core.models import PublicIdModel, TimeStampedModel


class LookupItem(TimeStampedModel, PublicIdModel):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=150)
    sort_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True
        ordering = ["sort_order", "name"]

    def __str__(self) -> str:
        return self.name


class Country(LookupItem):
    iso_code = models.CharField(max_length=2, unique=True)

    class Meta(LookupItem.Meta):
        db_table = "lookup_countries"


class Region(LookupItem):
    country = models.ForeignKey(
        Country, on_delete=models.CASCADE, related_name="regions"
    )
    code = models.CharField(max_length=64)

    class Meta:
        db_table = "lookup_regions"
        ordering = ["sort_order", "name"]
        unique_together = ("country", "code")


class Skill(LookupItem):
    class Meta(LookupItem.Meta):
        db_table = "lookup_skills"


class WorkModel(LookupItem):
    class Meta(LookupItem.Meta):
        db_table = "lookup_work_models"


class JobType(LookupItem):
    class Meta(LookupItem.Meta):
        db_table = "lookup_job_types"


class ExperienceLevel(LookupItem):
    class Meta(LookupItem.Meta):
        db_table = "lookup_experience_levels"


class WorkAuthorization(LookupItem):
    class Meta(LookupItem.Meta):
        db_table = "lookup_work_authorizations"


class TargetRole(LookupItem):
    class Meta(LookupItem.Meta):
        db_table = "lookup_target_roles"
