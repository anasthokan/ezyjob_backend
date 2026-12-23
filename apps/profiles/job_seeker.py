"""Job-seeker registration profile used by the five-step signup form."""

from __future__ import annotations

import json
import re
from datetime import datetime

from django.conf import settings
from django.utils import timezone
from djangorestframework_camel_case.util import underscoreize
from rest_framework import serializers

from apps.autofill.models import AutofillProfile, CustomAnswer
from apps.documents.models import CoverLetterTemplate, Document
from apps.documents.services import save_uploaded_document, set_default_template
from apps.lookups.models import Skill
from apps.profiles.models import Education, Experience, Onboarding, Profile, ProfilePreferences, ProfileSkill

YES_NO = ("yes", "no")
YES_NO_DECLINE = ("yes", "no", "declineToAnswer")
GENDER_CHOICES = ("male", "female", "nonbinary", "declineToAnswer")
RACE_CHOICES = (
    "American Indian or Alaska Native",
    "Asian",
    "Black or African American",
    "Hispanic or Latino",
    "Native Hawaiian or Other Pacific Islander",
    "White",
    "Two or More Races",
    "declineToAnswer",
)
COVER_LETTER_TEMPLATE_NAME = "Registration Cover Letter"
IDENTITY_FIELDS = {"email", "password", "first_name", "last_name", "role"}


def _choice(options: tuple[str, ...], **kwargs) -> serializers.ChoiceField:
    return serializers.ChoiceField(
        choices=[*options, ""],
        required=False,
        allow_blank=True,
        **kwargs,
    )


class JSONListField(serializers.ListField):
    """Accept a list or a JSON string (multipart forms send nested lists as text)."""

    def to_internal_value(self, data):
        # Multipart parsers expose a single JSON string as a one-item list.
        if isinstance(data, list) and len(data) == 1 and isinstance(data[0], str):
            data = data[0]
        if isinstance(data, str):
            if not data.strip():
                data = []
            else:
                try:
                    data = json.loads(data)
                except json.JSONDecodeError as exc:
                    raise serializers.ValidationError("Invalid JSON list.") from exc
        if isinstance(data, (list, dict)):
            options = getattr(settings, "JSON_CAMEL_CASE", {}).get("JSON_UNDERSCOREIZE", {})
            data = underscoreize(data, **options)
        return super().to_internal_value(data)


class RegistrationExperienceSerializer(serializers.Serializer):
    company = serializers.CharField(max_length=255, required=False, allow_blank=True)
    title = serializers.CharField(max_length=255, required=False, allow_blank=True)
    start_date = serializers.CharField(max_length=64, required=False, allow_blank=True)
    end_date = serializers.CharField(max_length=64, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)


class RegistrationEducationSerializer(serializers.Serializer):
    school = serializers.CharField(max_length=255, required=False, allow_blank=True)
    degree = serializers.CharField(max_length=255, required=False, allow_blank=True)
    field_of_study = serializers.CharField(max_length=255, required=False, allow_blank=True)
    graduation_year = serializers.CharField(max_length=16, required=False, allow_blank=True)
    gpa = serializers.CharField(max_length=64, required=False, allow_blank=True)

    def validate(self, attrs):
        if _blank_row(attrs, ("school", "degree", "field_of_study", "graduation_year", "gpa")):
            return attrs
        if not (attrs.get("school") or "").strip():
            raise serializers.ValidationError({"school": "School is required."})
        return attrs


class SkillNameListField(JSONListField):
    child = serializers.CharField(allow_blank=True)

    def to_internal_value(self, data):
        if isinstance(data, str) and data.strip() and not data.strip().startswith("["):
            data = [part.strip() for part in data.split(",") if part.strip()]
        return super().to_internal_value(data)


class RegistrationCustomQASerializer(serializers.Serializer):
    keywords = serializers.CharField(required=False, allow_blank=True)
    answer = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        keywords = (attrs.get("keywords") or "").strip()
        answer = (attrs.get("answer") or "").strip()
        if keywords and not answer:
            raise serializers.ValidationError({"answer": "An answer is required when keywords are set."})
        if answer and not keywords:
            raise serializers.ValidationError(
                {"keywords": "Keywords are required when an answer is set."}
            )
        attrs["keywords"] = keywords
        attrs["answer"] = answer
        return attrs


class JobSeekerProfileFieldsSerializer(serializers.Serializer):
    """Shared registration fields. Identity fields are added by the auth serializer."""

    preferred_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    pronouns = serializers.CharField(max_length=64, required=False, allow_blank=True)
    phone_country_code = serializers.CharField(max_length=8, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=40, required=False, allow_blank=True)
    address_line1 = serializers.CharField(max_length=255, required=False, allow_blank=True)
    address_line2 = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=120, required=False, allow_blank=True)
    state = serializers.CharField(max_length=120, required=False, allow_blank=True)
    zip = serializers.CharField(
        source="postal_code", max_length=32, required=False, allow_blank=True
    )
    country = serializers.CharField(
        source="country_name", max_length=120, required=False, allow_blank=True
    )
    linkedin = serializers.URLField(
        source="linkedin_url", required=False, allow_blank=True
    )
    github = serializers.URLField(source="github_url", required=False, allow_blank=True)
    portfolio = serializers.URLField(
        source="portfolio_url", required=False, allow_blank=True
    )
    website = serializers.URLField(
        source="personal_website", required=False, allow_blank=True
    )
    work_authorized = _choice(YES_NO)
    needs_sponsorship = _choice(YES_NO, source="needs_sponsorship_answer")
    willing_to_relocate = _choice(YES_NO)
    remote_ok = _choice(YES_NO)
    over18 = _choice(YES_NO, source="over_18")
    desired_salary = serializers.CharField(max_length=64, required=False, allow_blank=True)
    notice_period = serializers.CharField(max_length=120, required=False, allow_blank=True)
    how_heard = serializers.CharField(max_length=255, required=False, allow_blank=True)
    gender = _choice(GENDER_CHOICES)
    race_ethnicity = _choice(RACE_CHOICES)
    veteran_status = _choice(YES_NO_DECLINE)
    disability_status = _choice(YES_NO_DECLINE)
    cover_letter = serializers.CharField(required=False, allow_blank=True)
    executive_summary = serializers.CharField(
        source="professional_summary", required=False, allow_blank=True
    )
    work_auth_type = serializers.CharField(max_length=120, required=False, allow_blank=True)
    work_auth_validity = serializers.CharField(max_length=64, required=False, allow_blank=True)
    skills = SkillNameListField(required=False)
    avatar = serializers.FileField(required=False, allow_null=True, write_only=True)

    def validate_avatar(self, upload):
        return _validate_avatar(upload)
    accepted_terms = serializers.BooleanField(required=False)
    experiences = JSONListField(
        child=RegistrationExperienceSerializer(), required=False
    )
    educations = JSONListField(
        child=RegistrationEducationSerializer(), required=False
    )
    custom_qa = JSONListField(
        child=RegistrationCustomQASerializer(), required=False
    )
    resume = serializers.FileField(required=False, allow_null=True, write_only=True)
    cover_letter_file = serializers.FileField(
        required=False, allow_null=True, write_only=True
    )


class JobSeekerProfileUpdateSerializer(JobSeekerProfileFieldsSerializer):
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)

    def validate_avatar(self, upload):
        return _validate_avatar(upload)

    def validate(self, attrs):
        if attrs.get("accepted_terms") is False:
            raise serializers.ValidationError(
                {"accepted_terms": "You must accept the Terms and Privacy Policy."}
            )
        return attrs


def _validate_avatar(upload):
    if upload in (None, ""):
        return upload
    if upload.size > 5 * 1024 * 1024:
        raise serializers.ValidationError("Choose an image under 5MB.")
    content_type = getattr(upload, "content_type", "") or ""
    if content_type not in {"image/png", "image/jpeg", "image/webp"}:
        raise serializers.ValidationError("Choose a PNG, JPG, or WebP image.")
    return upload


def _parse_date_label(value: str) -> tuple[datetime.date | None, bool]:
    raw = (value or "").strip()
    if not raw:
        return None, False
    if raw.lower() == "present":
        return None, True
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            parsed = datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
        if fmt == "%Y-%m":
            parsed = parsed.replace(day=1)
        elif fmt == "%Y":
            parsed = parsed.replace(month=1, day=1)
        return parsed, False
    return None, False


def _blank_row(row: dict, keys: tuple[str, ...]) -> bool:
    return not any((row.get(key) or "").strip() for key in keys)


def _sync_cover_letter(user, text: str) -> None:
    template = CoverLetterTemplate.objects.filter(
        user=user, name=COVER_LETTER_TEMPLATE_NAME
    ).first()
    if text:
        if template is None:
            template = CoverLetterTemplate.objects.create(
                user=user,
                name=COVER_LETTER_TEMPLATE_NAME,
                body=text,
                is_default=True,
            )
        else:
            template.body = text
            template.save(update_fields=["body", "updated_at"])
        set_default_template(template)
        return
    if template is not None:
        template.delete()


def _replace_experiences(user, rows: list[dict]) -> None:
    user.experiences.all().delete()
    for row in rows:
        if _blank_row(row, ("company", "title", "start_date", "end_date", "description")):
            continue
        start_label = (row.get("start_date") or "").strip()
        end_label = (row.get("end_date") or "").strip()
        start_date, _ = _parse_date_label(start_label)
        end_date, is_current = _parse_date_label(end_label)
        Experience.objects.create(
            user=user,
            company_name=(row.get("company") or "").strip(),
            title=(row.get("title") or "").strip(),
            start_date=start_date,
            end_date=None if is_current else end_date,
            start_label=start_label,
            end_label=end_label,
            is_current=is_current,
            description=(row.get("description") or "").strip(),
        )


def _replace_educations(user, rows: list[dict]) -> None:
    user.educations.all().delete()
    for row in rows:
        if _blank_row(row, ("school", "degree", "field_of_study", "graduation_year", "gpa")):
            continue
        school = (row.get("school") or "").strip()
        if not school:
            continue
        year = (row.get("graduation_year") or "").strip()
        end_date, _ = _parse_date_label(year)
        Education.objects.create(
            user=user,
            school=school,
            degree=(row.get("degree") or "").strip(),
            field_of_study=(row.get("field_of_study") or "").strip(),
            graduation_year=year,
            end_date=end_date,
            grade=(row.get("gpa") or "").strip(),
        )


def _replace_custom_answers(user, rows: list[dict]) -> None:
    user.custom_answers.filter(category="registration").delete()
    for row in rows:
        keywords = (row.get("keywords") or "").strip()
        answer = (row.get("answer") or "").strip()
        if not keywords and not answer:
            continue
        CustomAnswer.objects.create(
            user=user,
            question=keywords[:500],
            keywords=keywords,
            answer=answer,
            category="registration",
        )


def _skill_code(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48] or "skill"
    code = base
    suffix = 2
    while Skill.objects.filter(code=code).exists():
        code = f"{base}-{suffix}"[:64]
        suffix += 1
    return code


def _replace_skills(user, names: list[str]) -> None:
    user.profile_skills.all().delete()
    seen: set[str] = set()
    for raw in names:
        name = (raw or "").strip()
        key = name.lower()
        if not name or key in seen:
            continue
        seen.add(key)
        skill = Skill.objects.filter(name__iexact=name).first()
        if skill is None:
            skill = Skill.objects.create(code=_skill_code(name), name=name[:150])
        ProfileSkill.objects.create(user=user, skill=skill)


def apply_job_seeker_profile(
    user, data: dict, *, resume=None, cover_letter_file=None, avatar=None
) -> None:
    """Write registration fields onto the candidate and related records."""
    profile, _ = Profile.objects.get_or_create(user=user)
    prefs, _ = ProfilePreferences.objects.get_or_create(user=user)
    onboarding, _ = Onboarding.objects.get_or_create(user=user)

    user_fields = []
    for field in ("first_name", "last_name"):
        if field in data:
            setattr(user, field, data[field])
            user_fields.append(field)
    if user_fields:
        user.save(update_fields=user_fields)

    profile_fields = [
        "preferred_name",
        "pronouns",
        "phone_country_code",
        "phone",
        "address_line1",
        "address_line2",
        "city",
        "state",
        "postal_code",
        "country_name",
        "linkedin_url",
        "github_url",
        "portfolio_url",
        "personal_website",
        "work_authorized",
        "needs_sponsorship_answer",
        "willing_to_relocate",
        "remote_ok",
        "over_18",
        "desired_salary",
        "notice_period",
        "how_heard",
        "gender",
        "race_ethnicity",
        "veteran_status",
        "disability_status",
        "work_auth_type",
        "work_auth_validity",
        "professional_summary",
        "cover_letter",
    ]
    changed = []
    for field in profile_fields:
        if field in data:
            setattr(profile, field, data.get(field) or "")
            changed.append(field)

    if "needs_sponsorship_answer" in data:
        answer = data.get("needs_sponsorship_answer") or ""
        if answer in YES_NO:
            prefs.needs_sponsorship = answer == "yes"
            prefs.save(update_fields=["needs_sponsorship", "updated_at"])

    if data.get("accepted_terms") is True:
        profile.accepted_terms = True
        profile.registration_completed_at = profile.registration_completed_at or timezone.now()
        changed.extend(["accepted_terms", "registration_completed_at"])
        onboarding.completed_at = onboarding.completed_at or timezone.now()
        onboarding.career_goals_completed = True
        onboarding.job_preferences_completed = True
        onboarding.application_target_completed = True

    if "cover_letter" in data:
        _sync_cover_letter(user, data.get("cover_letter") or "")

    if "experiences" in data:
        _replace_experiences(user, data["experiences"])
    if "educations" in data:
        _replace_educations(user, data["educations"])
    if "custom_qa" in data:
        _replace_custom_answers(user, data["custom_qa"])
    if "skills" in data:
        _replace_skills(user, data["skills"])

    upload = avatar if avatar is not None else data.get("avatar")
    if upload not in (None, ""):
        if profile.avatar:
            profile.avatar.delete(save=False)
        profile.avatar = upload
        profile.avatar_preset = ""
        changed.extend(["avatar", "avatar_preset"])

    if resume is not None:
        save_uploaded_document(
            user=user,
            upload=resume,
            document_type="resume",
            name=getattr(resume, "name", "Resume"),
            set_as_default=True,
        )
        onboarding.resume_uploaded = True

    if cover_letter_file is not None:
        save_uploaded_document(
            user=user,
            upload=cover_letter_file,
            document_type="cover_letter",
            name=getattr(cover_letter_file, "name", "Cover Letter"),
            set_as_default=True,
        )

    if changed:
        profile.save(update_fields=[*set(changed), "updated_at"])
    onboarding.save()
    _sync_autofill(user, profile)


def _label_or_date(label: str, value) -> str:
    if label:
        return label
    if value is None:
        return ""
    return value.isoformat()


def _document_payload(document: Document | None, *, fallback_name: str, uploaded: bool) -> dict:
    if document is None:
        return {
            "mode": "custom" if uploaded else "default",
            "filename": fallback_name,
            "public_id": None,
        }
    return {
        "mode": "custom",
        "filename": document.original_filename or document.name,
        "public_id": str(document.public_id),
    }


def build_job_seeker_profile(user) -> dict:
    """Return the signup form shape so the client can reload a saved profile."""
    profile, _ = Profile.objects.get_or_create(user=user)
    resume = (
        Document.objects.filter(user=user, document_type="resume", is_default=True).first()
        or Document.objects.filter(user=user, document_type="resume").first()
    )
    cover_file = (
        Document.objects.filter(user=user, document_type="cover_letter", is_default=True).first()
        or Document.objects.filter(user=user, document_type="cover_letter").first()
    )
    first = user.first_name or "Job"
    last = user.last_name or "Seeker"
    experiences = [
        {
            "public_id": str(item.public_id),
            "company": item.company_name,
            "title": item.title,
            "start_date": _label_or_date(item.start_label, item.start_date),
            "end_date": "Present" if item.is_current and not item.end_label else _label_or_date(item.end_label, item.end_date),
            "description": item.description,
        }
        for item in user.experiences.all()
    ]
    educations = [
        {
            "public_id": str(item.public_id),
            "school": item.school,
            "degree": item.degree,
            "field_of_study": item.field_of_study,
            "graduation_year": item.graduation_year or (str(item.end_date.year) if item.end_date else ""),
            "gpa": item.grade,
        }
        for item in user.educations.all()
    ]
    custom_qa = [
        {
            "public_id": str(item.public_id),
            "keywords": item.keywords or item.question,
            "answer": item.answer,
        }
        for item in user.custom_answers.all()
    ]
    return {
        "first_name": user.first_name,
        "last_name": user.last_name,
        "preferred_name": profile.preferred_name,
        "pronouns": profile.pronouns,
        "email": user.email,
        "phone_country_code": profile.phone_country_code,
        "phone": profile.phone,
        "address_line1": profile.address_line1,
        "address_line2": profile.address_line2,
        "city": profile.city,
        "state": profile.state,
        "zip": profile.postal_code,
        "country": profile.country_name,
        "linkedin": profile.linkedin_url,
        "github": profile.github_url,
        "portfolio": profile.portfolio_url,
        "website": profile.personal_website,
        "work_authorized": profile.work_authorized,
        "needs_sponsorship": profile.needs_sponsorship_answer,
        "willing_to_relocate": profile.willing_to_relocate,
        "remote_ok": profile.remote_ok,
        "over18": profile.over_18,
        "desired_salary": profile.desired_salary,
        "notice_period": profile.notice_period,
        "how_heard": profile.how_heard,
        "gender": profile.gender,
        "race_ethnicity": profile.race_ethnicity,
        "veteran_status": profile.veteran_status,
        "disability_status": profile.disability_status,
        "cover_letter": profile.cover_letter,
        "executive_summary": profile.professional_summary,
        "professional_summary": profile.professional_summary,
        "work_auth_type": profile.work_auth_type,
        "work_auth_validity": profile.work_auth_validity,
        "skills": [
            item.skill.name
            for item in user.profile_skills.select_related("skill")
        ],
        "cover_letter_file": (
            {
                "filename": cover_file.original_filename or cover_file.name,
                "public_id": str(cover_file.public_id),
            }
            if cover_file
            else None
        ),
        "resume_option": "custom" if resume else "default",
        "resume": _document_payload(
            resume,
            fallback_name=f"{first}_{last}_Default_Resume.pdf",
            uploaded=bool(resume),
        ),
        "experiences": experiences,
        "educations": educations,
        "customQA": custom_qa,
        "accepted_terms": profile.accepted_terms,
        "registration_completed": profile.registration_completed_at is not None,
    }


def _sync_autofill(user, profile: Profile) -> None:
    autofill, _ = AutofillProfile.objects.get_or_create(user=user)
    autofill.phone = profile.phone
    autofill.address_line1 = profile.address_line1
    autofill.address_line2 = profile.address_line2
    autofill.city = profile.city
    autofill.region = profile.state
    autofill.postal_code = profile.postal_code
    autofill.country = profile.country_name
    autofill.data = build_job_seeker_profile(user)
    autofill.save()
