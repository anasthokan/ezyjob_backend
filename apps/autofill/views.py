from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.autofill.models import AutofillProfile, CustomAnswer
from apps.autofill.serializers import AutofillProfileSerializer, CustomAnswerSerializer
from apps.core.exceptions import NotFoundError
from apps.core.responses import created_response, success_response
from apps.profiles.job_seeker import (
    JobSeekerProfileUpdateSerializer,
    apply_job_seeker_profile,
    build_job_seeker_profile,
)


def _profile(user) -> AutofillProfile:
    profile, _ = AutofillProfile.objects.get_or_create(user=user)
    return profile


def _seeker_payload(request):
    source = request.data
    payload = source.copy() if hasattr(source, "copy") else dict(source)
    if "resume" in payload and "resume" not in request.FILES:
        payload.pop("resume", None)
    if "cover_letter_file" in payload and "cover_letter_file" not in request.FILES:
        payload.pop("cover_letter_file", None)
    nested = payload.get("data")
    if isinstance(nested, dict):
        payload.pop("data", None)
        for key, value in nested.items():
            payload.setdefault(key, value)
    if payload.get("region") and not payload.get("state"):
        payload["state"] = payload.get("region")
    if payload.get("postal_code") and not payload.get("zip"):
        payload["zip"] = payload.get("postal_code")
    for key in ("public_id", "email", "languages", "password"):
        payload.pop(key, None)
    return payload


def _autofill_payload(user):
    record = _profile(user)
    payload = AutofillProfileSerializer(record).data
    payload["data"] = build_job_seeker_profile(user)
    return payload


class AutofillProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Autofill"])
    def get(self, request):
        return success_response(
            data=_autofill_payload(request.user),
            message="Autofill profile retrieved.",
        )

    @extend_schema(tags=["Autofill"], request=JobSeekerProfileUpdateSerializer)
    def patch(self, request):
        serializer = JobSeekerProfileUpdateSerializer(
            data=_seeker_payload(request), partial=True
        )
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        resume = data.pop("resume", None)
        cover_letter_file = data.pop("cover_letter_file", None)
        avatar = data.pop("avatar", None)
        apply_job_seeker_profile(
            request.user,
            data,
            resume=resume,
            cover_letter_file=cover_letter_file,
            avatar=avatar,
        )
        return success_response(
            data=_autofill_payload(request.user),
            message="Autofill profile updated.",
        )


class CustomAnswerListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Autofill"])
    def get(self, request):
        items = CustomAnswer.objects.filter(user=request.user)
        return success_response(
            data=CustomAnswerSerializer(items, many=True).data,
            message="Custom answers retrieved.",
        )

    @extend_schema(tags=["Autofill"], request=CustomAnswerSerializer)
    def post(self, request):
        serializer = CustomAnswerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data)


class CustomAnswerDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, public_id) -> CustomAnswer:
        obj = CustomAnswer.objects.filter(user=request.user, public_id=public_id).first()
        if obj is None:
            raise NotFoundError("Custom answer not found.")
        return obj

    @extend_schema(tags=["Autofill"], request=CustomAnswerSerializer)
    def patch(self, request, public_id):
        serializer = CustomAnswerSerializer(
            self._get(request, public_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Custom answer updated.")

    @extend_schema(tags=["Autofill"])
    def delete(self, request, public_id):
        self._get(request, public_id).delete()
        return success_response(data={}, message="Custom answer deleted.")
