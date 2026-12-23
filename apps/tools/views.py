from django.http import FileResponse
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.core.exceptions import NotFoundError
from apps.core.responses import accepted_response, created_response, success_response
from apps.core.throttles import AIAnalysisThrottle, ConversionThrottle, SponsorshipCheckThrottle
from apps.documents.models import Document
from apps.profiles.serializers import ProfileSerializer
from apps.profiles.views import _profile
from apps.tools.models import ATSAnalysis, Conversion
from apps.tools.services import run_ats_analysis, run_conversion, sponsorship_check


class ATSCreateSerializer(serializers.Serializer):
    document_id = serializers.UUIDField(required=False, allow_null=True)
    job_id = serializers.UUIDField(required=False, allow_null=True)
    job_title = serializers.CharField(required=False, allow_blank=True)
    job_description = serializers.CharField(required=False, allow_blank=True)


class ATSSerializer(serializers.ModelSerializer):
    class Meta:
        model = ATSAnalysis
        fields = (
            "public_id",
            "job_title",
            "status",
            "score",
            "matched_keywords",
            "missing_keywords",
            "summary",
            "created_at",
        )


class ConversionCreateSerializer(serializers.Serializer):
    document_id = serializers.UUIDField()
    conversion_type = serializers.CharField()


class ConversionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Conversion
        fields = ("public_id", "conversion_type", "status", "created_at")


class SponsorshipSerializer(serializers.Serializer):
    query = serializers.CharField(required=False, allow_blank=True)
    company_id = serializers.UUIDField(required=False, allow_null=True)


class ATSListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AIAnalysisThrottle]

    @extend_schema(tags=["Tools"])
    def get(self, request):
        items = ATSAnalysis.objects.filter(user=request.user)
        return success_response(
            data=ATSSerializer(items, many=True).data, message="ATS analyses retrieved."
        )

    @extend_schema(tags=["Tools"], request=ATSCreateSerializer)
    def post(self, request):
        serializer = ATSCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        analysis = run_ats_analysis(user=request.user, **serializer.validated_data)
        return created_response(data=ATSSerializer(analysis).data, message="ATS analysis completed.")


class ATSDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Tools"])
    def get(self, request, public_id):
        analysis = ATSAnalysis.objects.filter(user=request.user, public_id=public_id).first()
        if analysis is None:
            raise NotFoundError("ATS analysis not found.")
        return success_response(data=ATSSerializer(analysis).data, message="ATS analysis retrieved.")


class ConversionCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ConversionThrottle]

    @extend_schema(tags=["Tools"], request=ConversionCreateSerializer)
    def post(self, request):
        serializer = ConversionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = Document.objects.filter(
            user=request.user, public_id=serializer.validated_data["document_id"]
        ).first()
        if document is None:
            raise NotFoundError("Document not found.")
        conversion = run_conversion(
            user=request.user,
            document=document,
            conversion_type=serializer.validated_data["conversion_type"],
        )
        return accepted_response(
            data=ConversionSerializer(conversion).data, message="Conversion completed."
        )


class ConversionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, user, public_id):
        obj = Conversion.objects.filter(user=user, public_id=public_id).first()
        if obj is None:
            raise NotFoundError("Conversion not found.")
        return obj

    @extend_schema(tags=["Tools"])
    def get(self, request, public_id):
        return success_response(
            data=ConversionSerializer(self._get(request.user, public_id)).data,
            message="Conversion retrieved.",
        )


class ConversionDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Tools"])
    def get(self, request, public_id):
        conversion = Conversion.objects.filter(user=request.user, public_id=public_id).first()
        if conversion is None or not conversion.output_file:
            raise NotFoundError("Conversion not found.")
        return FileResponse(
            conversion.output_file.open("rb"),
            as_attachment=True,
            filename=conversion.output_file.name.split("/")[-1],
        )


class SponsorshipCheckView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [SponsorshipCheckThrottle]

    @extend_schema(tags=["Tools"], request=SponsorshipSerializer)
    def post(self, request):
        serializer = SponsorshipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success_response(
            data=sponsorship_check(**serializer.validated_data),
            message="Sponsorship check completed.",
        )


class AutofillProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Tools"])
    def get(self, request):
        profile = _profile(request.user)
        data = ProfileSerializer(profile, context={"request": request}).data
        data["email"] = request.user.email
        data["first_name"] = request.user.first_name
        data["last_name"] = request.user.last_name
        data["skills"] = list(
            request.user.profile_skills.select_related("skill").values_list("skill__name", flat=True)
        )
        return success_response(data=data, message="Autofill profile retrieved.")
