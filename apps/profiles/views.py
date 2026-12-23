from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.core.exceptions import NotFoundError
from apps.core.responses import created_response, success_response
from apps.profiles.models import (
    Certification,
    Education,
    Experience,
    Profile,
    ProfilePreferences,
    ProfileSkill,
)
from apps.profiles.job_seeker import (
    JobSeekerProfileUpdateSerializer,
    apply_job_seeker_profile,
    build_job_seeker_profile,
)
from apps.profiles.serializers import (
    ApplicationTargetSerializer,
    AvatarPresetSerializer,
    CareerGoalsSerializer,
    CertificationSerializer,
    EducationSerializer,
    ExperienceSerializer,
    JobPreferencesOnboardingSerializer,
    OnboardingSerializer,
    PreferencesSerializer,
    ProfileSerializer,
    ProfileSkillSerializer,
)


def _profile(user) -> Profile:
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def _prefs(user) -> ProfilePreferences:
    prefs, _ = ProfilePreferences.objects.get_or_create(user=user)
    return prefs


def _onboarding(user):
    from apps.profiles.models import Onboarding

    onboarding, _ = Onboarding.objects.get_or_create(user=user)
    return onboarding


def _strength(user) -> dict:
    profile = _profile(user)
    prefs = _prefs(user)
    checks = {
        "headline": bool(profile.headline),
        "summary": bool(profile.professional_summary),
        "location": bool(profile.city or profile.country_id),
        "experience": user.experiences.exists(),
        "education": user.educations.exists(),
        "skills": user.profile_skills.exists(),
        "avatar": bool(profile.avatar or profile.avatar_preset),
        "phone": bool(profile.phone),
        "linkedin": bool(profile.linkedin_url),
        "preferences": bool(prefs.minimum_salary or prefs.work_models.exists()),
    }
    score = int(round(100 * sum(1 for value in checks.values() if value) / len(checks)))
    if score >= 80:
        label = "Strong"
    elif score >= 50:
        label = "Good"
    else:
        label = "Getting started"
    return {"score": score, "label": label, "checks": checks}


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def get(self, request):
        serializer = ProfileSerializer(
            _profile(request.user), context={"request": request}
        )
        return success_response(data=serializer.data, message="Profile retrieved successfully.")

    @extend_schema(tags=["Profile"], request=ProfileSerializer)
    def patch(self, request):
        serializer = ProfileSerializer(
            _profile(request.user),
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Profile updated successfully.")


class JobSeekerProfileView(APIView):
    """Read and update the five-step job seeker registration profile."""

    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def get(self, request):
        return success_response(
            data=build_job_seeker_profile(request.user),
            message="Job seeker profile retrieved successfully.",
        )

    @extend_schema(tags=["Profile"], request=JobSeekerProfileUpdateSerializer)
    def patch(self, request):
        serializer = JobSeekerProfileUpdateSerializer(data=request.data, partial=True)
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
            data=build_job_seeker_profile(request.user),
            message="Job seeker profile updated successfully.",
        )


class AvatarView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(tags=["Profile"])
    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"file": "An image file is required."})
        if upload.size > 5 * 1024 * 1024:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"file": "Choose an image under 5MB."})
        if (upload.content_type or "") not in {"image/png", "image/jpeg", "image/webp"}:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"file": "Choose a PNG, JPG, or WebP image."})
        profile = _profile(request.user)
        profile.avatar = upload
        profile.avatar_preset = ""
        profile.save(update_fields=["avatar", "avatar_preset", "updated_at"])
        return success_response(
            data=ProfileSerializer(profile, context={"request": request}).data,
            message="Avatar uploaded successfully.",
        )

    @extend_schema(tags=["Profile"])
    def delete(self, request):
        profile = _profile(request.user)
        if profile.avatar:
            profile.avatar.delete(save=False)
        profile.avatar = None
        profile.avatar_preset = ""
        profile.save(update_fields=["avatar", "avatar_preset", "updated_at"])
        return success_response(data={}, message="Avatar deleted successfully.")


class AvatarPresetView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    @extend_schema(tags=["Profile"], request=AvatarPresetSerializer)
    def post(self, request):
        serializer = AvatarPresetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = _profile(request.user)
        if profile.avatar:
            profile.avatar.delete(save=False)
            profile.avatar = None
        profile.avatar_preset = serializer.validated_data["preset_id"]
        profile.save(update_fields=["avatar", "avatar_preset", "updated_at"])
        return success_response(
            data=ProfileSerializer(profile, context={"request": request}).data,
            message="Avatar preset saved.",
        )


class ProfileStrengthView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def get(self, request):
        return success_response(
            data=_strength(request.user), message="Profile strength retrieved successfully."
        )


class PreferencesView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def get(self, request):
        serializer = PreferencesSerializer(_prefs(request.user))
        return success_response(
            data=serializer.data, message="Preferences retrieved successfully."
        )

    @extend_schema(tags=["Profile"], request=PreferencesSerializer)
    def patch(self, request):
        serializer = PreferencesSerializer(
            _prefs(request.user), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Preferences updated successfully.")

    @extend_schema(tags=["Profile"], request=PreferencesSerializer)
    def put(self, request):
        return self.patch(request)


class ExperienceListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def get(self, request):
        items = request.user.experiences.all()
        return success_response(
            data=ExperienceSerializer(items, many=True).data,
            message="Experiences retrieved successfully.",
        )

    @extend_schema(tags=["Profile"], request=ExperienceSerializer)
    def post(self, request):
        serializer = ExperienceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data)


class ExperienceDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, public_id):
        obj = request.user.experiences.filter(public_id=public_id).first()
        if obj is None:
            raise NotFoundError("Experience not found.")
        return obj

    @extend_schema(tags=["Profile"])
    def get(self, request, public_id):
        return success_response(
            data=ExperienceSerializer(self._get(request, public_id)).data,
            message="Experience retrieved successfully.",
        )

    @extend_schema(tags=["Profile"], request=ExperienceSerializer)
    def patch(self, request, public_id):
        serializer = ExperienceSerializer(
            self._get(request, public_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Experience updated successfully.")

    @extend_schema(tags=["Profile"])
    def delete(self, request, public_id):
        self._get(request, public_id).delete()
        return success_response(data={}, message="Experience deleted successfully.")


class EducationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def get(self, request):
        return success_response(
            data=EducationSerializer(request.user.educations.all(), many=True).data,
            message="Educations retrieved successfully.",
        )

    @extend_schema(tags=["Profile"], request=EducationSerializer)
    def post(self, request):
        serializer = EducationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data)


class EducationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, public_id):
        obj = request.user.educations.filter(public_id=public_id).first()
        if obj is None:
            raise NotFoundError("Education not found.")
        return obj

    @extend_schema(tags=["Profile"])
    def get(self, request, public_id):
        return success_response(
            data=EducationSerializer(self._get(request, public_id)).data,
            message="Education retrieved successfully.",
        )

    @extend_schema(tags=["Profile"], request=EducationSerializer)
    def patch(self, request, public_id):
        serializer = EducationSerializer(
            self._get(request, public_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Education updated successfully.")

    @extend_schema(tags=["Profile"])
    def delete(self, request, public_id):
        self._get(request, public_id).delete()
        return success_response(data={}, message="Education deleted successfully.")


class CertificationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def get(self, request):
        return success_response(
            data=CertificationSerializer(request.user.certifications.all(), many=True).data,
            message="Certifications retrieved successfully.",
        )

    @extend_schema(tags=["Profile"], request=CertificationSerializer)
    def post(self, request):
        serializer = CertificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data)


class CertificationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, request, public_id):
        obj = request.user.certifications.filter(public_id=public_id).first()
        if obj is None:
            raise NotFoundError("Certification not found.")
        return obj

    @extend_schema(tags=["Profile"], request=CertificationSerializer)
    def patch(self, request, public_id):
        serializer = CertificationSerializer(
            self._get(request, public_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(
            data=serializer.data, message="Certification updated successfully."
        )

    @extend_schema(tags=["Profile"])
    def delete(self, request, public_id):
        self._get(request, public_id).delete()
        return success_response(data={}, message="Certification deleted successfully.")


class JobStatusView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"], request=ProfileSerializer)
    def patch(self, request):
        profile = _profile(request.user)
        status_value = request.data.get("job_search_status") or request.data.get("status")
        if not status_value:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"job_search_status": "This field is required."})
        profile.job_search_status = status_value
        profile.save(update_fields=["job_search_status", "updated_at"])
        return success_response(
            data=ProfileSerializer(profile, context={"request": request}).data,
            message="Job search status updated.",
        )


class TargetRoleListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def get(self, request):
        onboarding = _onboarding(request.user)
        roles = [
            {"public_id": str(role.public_id), "name": role.name, "code": role.code}
            for role in onboarding.target_roles.all()
        ]
        for name in onboarding.target_role_names or []:
            if name and not any(item["name"].lower() == name.lower() for item in roles):
                roles.append({"public_id": None, "name": name, "code": None})
        return success_response(data=roles, message="Target roles retrieved.")

    @extend_schema(tags=["Profile"])
    def post(self, request):
        from apps.lookups.models import TargetRole

        onboarding = _onboarding(request.user)
        name = (request.data.get("name") or request.data.get("title") or "").strip()
        role_id = request.data.get("role_id") or request.data.get("public_id")
        if role_id:
            role = TargetRole.objects.filter(public_id=role_id, is_active=True).first()
            if role is None:
                raise NotFoundError("Target role not found.")
            onboarding.target_roles.add(role)
            return created_response(
                data={"public_id": str(role.public_id), "name": role.name, "code": role.code}
            )
        if not name:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"name": "This field is required."})
        role = TargetRole.objects.filter(name__iexact=name, is_active=True).first()
        if role:
            onboarding.target_roles.add(role)
            return created_response(
                data={"public_id": str(role.public_id), "name": role.name, "code": role.code}
            )
        names = list(onboarding.target_role_names or [])
        if name not in names:
            names.append(name)
            onboarding.target_role_names = names
            onboarding.save(update_fields=["target_role_names", "updated_at"])
        return created_response(data={"public_id": None, "name": name, "code": None})


class TargetRoleDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def delete(self, request, public_id):
        onboarding = _onboarding(request.user)
        role = onboarding.target_roles.filter(public_id=public_id).first()
        if role is None:
            raise NotFoundError("Target role not found.")
        onboarding.target_roles.remove(role)
        return success_response(data={}, message="Target role removed.")


class SkillListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def get(self, request):
        return success_response(
            data=ProfileSkillSerializer(request.user.profile_skills.all(), many=True).data,
            message="Skills retrieved successfully.",
        )

    @extend_schema(tags=["Profile"], request=ProfileSkillSerializer)
    def post(self, request):
        serializer = ProfileSkillSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data)


class SkillDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"])
    def delete(self, request, public_id):
        skill = request.user.profile_skills.filter(skill__public_id=public_id).first()
        if skill is None:
            skill = request.user.profile_skills.filter(public_id=public_id).first()
        if skill is None:
            raise NotFoundError("Skill not found.")
        skill.delete()
        return success_response(data={}, message="Skill removed successfully.")


class OnboardingView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Onboarding"])
    def get(self, request):
        return success_response(
            data=OnboardingSerializer(_onboarding(request.user)).data,
            message="Onboarding progress retrieved successfully.",
        )


class CareerGoalsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Onboarding"], request=CareerGoalsSerializer)
    def patch(self, request):
        serializer = CareerGoalsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        onboarding = _onboarding(request.user)
        data = serializer.validated_data
        if "years_of_experience" in data:
            onboarding.years_of_experience = data["years_of_experience"]
        if "work_authorization_id" in data:
            onboarding.work_authorization = data["work_authorization_id"]
            profile = _profile(request.user)
            profile.work_authorization = data["work_authorization_id"]
            profile.save(update_fields=["work_authorization", "updated_at"])
        if "target_roles" in data:
            onboarding.target_role_names = data["target_roles"]
        onboarding.career_goals_completed = True
        onboarding.save()
        if "target_role_ids" in data:
            onboarding.target_roles.set(data["target_role_ids"])
        return success_response(
            data=OnboardingSerializer(onboarding).data, message="Career goals saved."
        )


class JobPreferencesOnboardingView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Onboarding"], request=JobPreferencesOnboardingSerializer)
    def patch(self, request):
        serializer = JobPreferencesOnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        onboarding = _onboarding(request.user)
        prefs = _prefs(request.user)
        data = serializer.validated_data
        if "country_id" in data:
            onboarding.country = data["country_id"]
            _profile(request.user).country = data["country_id"]
            _profile(request.user).save(update_fields=["country", "updated_at"])
        if "needs_sponsorship" in data:
            onboarding.needs_sponsorship = data["needs_sponsorship"]
            prefs.needs_sponsorship = data["needs_sponsorship"]
        if "minimum_salary" in data:
            onboarding.minimum_salary = data["minimum_salary"]
            prefs.minimum_salary = data["minimum_salary"]
        if "currency" in data:
            onboarding.currency = data["currency"]
            prefs.currency = data["currency"]
        onboarding.job_preferences_completed = True
        onboarding.save()
        prefs.save()
        if "region_ids" in data:
            onboarding.regions.set(data["region_ids"])
            prefs.preferred_locations.set(data["region_ids"])
        if "work_model_ids" in data:
            onboarding.work_models.set(data["work_model_ids"])
            prefs.work_models.set(data["work_model_ids"])
        if "job_type_ids" in data:
            onboarding.job_types.set(data["job_type_ids"])
        return success_response(
            data=OnboardingSerializer(onboarding).data, message="Job preferences saved."
        )


class OnboardingResumeView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(tags=["Onboarding"])
    def post(self, request):
        from apps.documents.services import save_uploaded_document

        upload = request.FILES.get("file")
        if upload is None:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"file": "A resume file is required."})
        set_default = str(request.data.get("setAsDefault") or request.data.get("set_as_default") or "true").lower() in {
            "1",
            "true",
            "yes",
        }
        document = save_uploaded_document(
            user=request.user,
            upload=upload,
            document_type="resume",
            name=getattr(upload, "name", "Resume"),
            set_as_default=set_default,
        )
        onboarding = _onboarding(request.user)
        onboarding.resume_uploaded = True
        onboarding.save(update_fields=["resume_uploaded", "updated_at"])
        return created_response(
            data={"document_id": str(document.public_id), "onboarding": OnboardingSerializer(onboarding).data},
            message="Resume uploaded successfully.",
        )


class ApplicationTargetView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Onboarding"], request=ApplicationTargetSerializer)
    def patch(self, request):
        serializer = ApplicationTargetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        onboarding = _onboarding(request.user)
        prefs = _prefs(request.user)
        onboarding.weekly_application_target = serializer.validated_data["weekly_application_target"]
        onboarding.application_target_completed = True
        onboarding.save()
        prefs.weekly_application_target = serializer.validated_data["weekly_application_target"]
        prefs.save(update_fields=["weekly_application_target", "updated_at"])
        return success_response(
            data=OnboardingSerializer(onboarding).data, message="Application target saved."
        )


class CompleteOnboardingView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Onboarding"])
    def post(self, request):
        onboarding = _onboarding(request.user)
        onboarding.completed_at = timezone.now()
        onboarding.save(update_fields=["completed_at", "updated_at"])
        return success_response(
            data=OnboardingSerializer(onboarding).data, message="Onboarding completed."
        )
