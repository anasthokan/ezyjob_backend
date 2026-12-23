from apps.core.api.routing import slash_path
from apps.lookups.views import (
    AllLookupsView,
    CityListView,
    CompanySizeListView,
    CountryListView,
    CountryRegionListView,
    DegreeListView,
    ExperienceLevelListView,
    IndustryListView,
    JobTypeListView,
    SkillSearchView,
    StateListView,
    TargetRoleListView,
    WorkModelListView,
)

urlpatterns = [
    *slash_path("", AllLookupsView.as_view(), name="lookups-all"),
    *slash_path("countries", CountryListView.as_view(), name="lookups-countries"),
    *slash_path(
        "countries/<uuid:public_id>/regions",
        CountryRegionListView.as_view(),
        name="lookups-country-regions",
    ),
    *slash_path("states", StateListView.as_view(), name="lookups-states"),
    *slash_path("cities", CityListView.as_view(), name="lookups-cities"),
    *slash_path("skills", SkillSearchView.as_view(), name="lookups-skills"),
    *slash_path("job-types", JobTypeListView.as_view(), name="lookups-job-types"),
    *slash_path("work-modes", WorkModelListView.as_view(), name="lookups-work-modes"),
    *slash_path(
        "experience-levels",
        ExperienceLevelListView.as_view(),
        name="lookups-experience-levels",
    ),
    *slash_path("industries", IndustryListView.as_view(), name="lookups-industries"),
    *slash_path("degrees", DegreeListView.as_view(), name="lookups-degrees"),
    *slash_path("company-sizes", CompanySizeListView.as_view(), name="lookups-company-sizes"),
    *slash_path("target-roles", TargetRoleListView.as_view(), name="lookups-target-roles"),
]
