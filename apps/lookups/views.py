from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.core.exceptions import NotFoundError
from apps.core.query import query_get
from apps.core.responses import success_response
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
from apps.lookups.serializers import (
    CountrySerializer,
    ExperienceLevelSerializer,
    JobTypeSerializer,
    RegionSerializer,
    SkillSerializer,
    TargetRoleSerializer,
    WorkAuthorizationSerializer,
    WorkModelSerializer,
)


def _active(model):
    return model.objects.filter(is_active=True)


class AllLookupsView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request):  # noqa: ARG002
        return success_response(
            data={
                "countries": CountrySerializer(_active(Country), many=True).data,
                "work_models": WorkModelSerializer(_active(WorkModel), many=True).data,
                "job_types": JobTypeSerializer(_active(JobType), many=True).data,
                "experience_levels": ExperienceLevelSerializer(
                    _active(ExperienceLevel), many=True
                ).data,
                "work_authorizations": WorkAuthorizationSerializer(
                    _active(WorkAuthorization), many=True
                ).data,
                "target_roles": TargetRoleSerializer(_active(TargetRole), many=True).data,
                "skills": SkillSerializer(_active(Skill)[:50], many=True).data,
            },
            message="Lookups retrieved successfully.",
        )


class CountryListView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request):  # noqa: ARG002
        return success_response(
            data=CountrySerializer(_active(Country), many=True).data,
            message="Countries retrieved successfully.",
        )


class CountryRegionListView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request, public_id):  # noqa: ARG002
        country = Country.objects.filter(public_id=public_id, is_active=True).first()
        if country is None:
            raise NotFoundError("Country not found.")
        regions = country.regions.filter(is_active=True)
        return success_response(
            data=RegionSerializer(regions, many=True).data,
            message="Regions retrieved successfully.",
        )


class SkillSearchView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request):
        search = (query_get(request, "search", "q") or "").strip()
        qs = _active(Skill)
        if search:
            qs = qs.filter(name__icontains=search)
        return success_response(
            data=SkillSerializer(qs[:50], many=True).data,
            message="Skills retrieved successfully.",
        )


class LookupListView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    model = None
    serializer_class = None
    label = "Items"

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request):  # noqa: ARG002
        return success_response(
            data=self.serializer_class(_active(self.model), many=True).data,
            message=f"{self.label} retrieved successfully.",
        )


class WorkModelListView(LookupListView):
    model = WorkModel
    serializer_class = WorkModelSerializer
    label = "Work modes"


class JobTypeListView(LookupListView):
    model = JobType
    serializer_class = JobTypeSerializer
    label = "Job types"


class ExperienceLevelListView(LookupListView):
    model = ExperienceLevel
    serializer_class = ExperienceLevelSerializer
    label = "Experience levels"


class TargetRoleListView(LookupListView):
    model = TargetRole
    serializer_class = TargetRoleSerializer
    label = "Target roles"


class DegreeListView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request):  # noqa: ARG002
        degrees = [
            {"code": "HIGH_SCHOOL", "name": "High School"},
            {"code": "ASSOCIATE", "name": "Associate"},
            {"code": "BACHELORS", "name": "Bachelor's"},
            {"code": "MASTERS", "name": "Master's"},
            {"code": "DOCTORATE", "name": "Doctorate"},
            {"code": "BOOTCAMP", "name": "Bootcamp"},
            {"code": "OTHER", "name": "Other"},
        ]
        return success_response(data=degrees, message="Degrees retrieved successfully.")


class IndustryListView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request):  # noqa: ARG002
        industries = [
            {"code": "TECH", "name": "Technology"},
            {"code": "FINANCE", "name": "Finance"},
            {"code": "HEALTHCARE", "name": "Healthcare"},
            {"code": "EDUCATION", "name": "Education"},
            {"code": "RETAIL", "name": "Retail"},
            {"code": "MANUFACTURING", "name": "Manufacturing"},
            {"code": "CONSULTING", "name": "Consulting"},
            {"code": "OTHER", "name": "Other"},
        ]
        return success_response(
            data=industries, message="Industries retrieved successfully."
        )


class CompanySizeListView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request):  # noqa: ARG002
        sizes = [
            {"code": "1-10", "name": "1-10"},
            {"code": "11-50", "name": "11-50"},
            {"code": "51-200", "name": "51-200"},
            {"code": "201-500", "name": "201-500"},
            {"code": "501-1000", "name": "501-1000"},
            {"code": "1001-5000", "name": "1001-5000"},
            {"code": "5000+", "name": "5000+"},
        ]
        return success_response(
            data=sizes, message="Company sizes retrieved successfully."
        )


class StateListView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request):
        country_code = (query_get(request, "country", "country_code") or "US").upper()
        country = Country.objects.filter(iso_code=country_code, is_active=True).first()
        if country is None:
            return success_response(data=[], message="States retrieved successfully.")
        regions = country.regions.filter(is_active=True)
        return success_response(
            data=RegionSerializer(regions, many=True).data,
            message="States retrieved successfully.",
        )


class CityListView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(tags=["Lookups"], auth=[])
    def get(self, request):
        # Cities are free-text on profiles; return distinct sample from jobs/profiles.
        from apps.jobs.models import Job
        from apps.profiles.models import Profile

        q = (query_get(request, "q", "search") or "").strip()
        cities = set()
        job_qs = Job.objects.exclude(location="").values_list("location", flat=True)[:200]
        profile_qs = Profile.objects.exclude(city="").values_list("city", flat=True)[:200]
        for value in list(job_qs) + list(profile_qs):
            city = (value or "").split(",")[0].strip()
            if city and (not q or q.lower() in city.lower()):
                cities.add(city)
        return success_response(
            data=sorted(cities)[:50],
            message="Cities retrieved successfully.",
        )
