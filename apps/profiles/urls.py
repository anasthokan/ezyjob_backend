from apps.core.api.routing import slash_path
from apps.profiles.views import (
    ApplicationTargetView,
    AvatarPresetView,
    AvatarView,
    CareerGoalsView,
    CertificationDetailView,
    CertificationListCreateView,
    CompleteOnboardingView,
    EducationDetailView,
    EducationListCreateView,
    ExperienceDetailView,
    ExperienceListCreateView,
    JobPreferencesOnboardingView,
    JobSeekerProfileView,
    JobStatusView,
    OnboardingResumeView,
    OnboardingView,
    PreferencesView,
    ProfileStrengthView,
    ProfileView,
    SkillDeleteView,
    SkillListCreateView,
    TargetRoleListCreateView,
    TargetRoleDeleteView,
)

profile_urlpatterns = [
    *slash_path("", ProfileView.as_view(), name="profile"),
    *slash_path("job-seeker", JobSeekerProfileView.as_view(), name="profile-job-seeker"),
    *slash_path("avatar", AvatarView.as_view(), name="profile-avatar"),
    *slash_path("avatar/preset", AvatarPresetView.as_view(), name="profile-avatar-preset"),
    *slash_path("photo", AvatarView.as_view(), name="profile-photo"),
    *slash_path("strength", ProfileStrengthView.as_view(), name="profile-strength"),
    *slash_path("completion", ProfileStrengthView.as_view(), name="profile-completion"),
    *slash_path("preferences", PreferencesView.as_view(), name="profile-preferences"),
    *slash_path("job-status", JobStatusView.as_view(), name="profile-job-status"),
    *slash_path("experiences", ExperienceListCreateView.as_view(), name="profile-experiences"),
    *slash_path(
        "experiences/<uuid:public_id>",
        ExperienceDetailView.as_view(),
        name="profile-experience-detail",
    ),
    *slash_path("educations", EducationListCreateView.as_view(), name="profile-educations"),
    *slash_path("education", EducationListCreateView.as_view(), name="profile-education"),
    *slash_path(
        "educations/<uuid:public_id>",
        EducationDetailView.as_view(),
        name="profile-education-detail",
    ),
    *slash_path(
        "education/<uuid:public_id>",
        EducationDetailView.as_view(),
        name="profile-education-detail-alias",
    ),
    *slash_path(
        "certifications",
        CertificationListCreateView.as_view(),
        name="profile-certifications",
    ),
    *slash_path(
        "certifications/<uuid:public_id>",
        CertificationDetailView.as_view(),
        name="profile-certification-detail",
    ),
    *slash_path("skills", SkillListCreateView.as_view(), name="profile-skills"),
    *slash_path("skills/<uuid:public_id>", SkillDeleteView.as_view(), name="profile-skill-delete"),
]

# Document paths: /api/v1/candidates/...
candidate_urlpatterns = [
    *slash_path("profile", ProfileView.as_view(), name="candidates-profile"),
    *slash_path(
        "profile/job-seeker",
        JobSeekerProfileView.as_view(),
        name="candidates-profile-job-seeker",
    ),
    *slash_path("profile/photo", AvatarView.as_view(), name="candidates-profile-photo"),
    *slash_path(
        "profile/completion",
        ProfileStrengthView.as_view(),
        name="candidates-profile-completion",
    ),
    *slash_path("job-status", JobStatusView.as_view(), name="candidates-job-status"),
    *slash_path("preferences", PreferencesView.as_view(), name="candidates-preferences"),
    *slash_path(
        "target-roles",
        TargetRoleListCreateView.as_view(),
        name="candidates-target-roles",
    ),
    *slash_path(
        "target-roles/<uuid:public_id>",
        TargetRoleDeleteView.as_view(),
        name="candidates-target-role-delete",
    ),
    *slash_path("experiences", ExperienceListCreateView.as_view(), name="candidates-experiences"),
    *slash_path(
        "experiences/<uuid:public_id>",
        ExperienceDetailView.as_view(),
        name="candidates-experience-detail",
    ),
    *slash_path("education", EducationListCreateView.as_view(), name="candidates-education"),
    *slash_path(
        "education/<uuid:public_id>",
        EducationDetailView.as_view(),
        name="candidates-education-detail",
    ),
    *slash_path(
        "certifications",
        CertificationListCreateView.as_view(),
        name="candidates-certifications",
    ),
    *slash_path(
        "certifications/<uuid:public_id>",
        CertificationDetailView.as_view(),
        name="candidates-certification-detail",
    ),
]

onboarding_urlpatterns = [
    *slash_path("", OnboardingView.as_view(), name="onboarding"),
    *slash_path("career-goals", CareerGoalsView.as_view(), name="onboarding-career-goals"),
    *slash_path(
        "job-preferences",
        JobPreferencesOnboardingView.as_view(),
        name="onboarding-job-preferences",
    ),
    *slash_path("resume", OnboardingResumeView.as_view(), name="onboarding-resume"),
    *slash_path(
        "application-target",
        ApplicationTargetView.as_view(),
        name="onboarding-application-target",
    ),
    *slash_path("complete", CompleteOnboardingView.as_view(), name="onboarding-complete"),
]
