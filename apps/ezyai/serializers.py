from __future__ import annotations

from rest_framework import serializers

from apps.ezyai.constants import (
    CATEGORIES,
    DEFAULT_AUTO_ANSWER,
    DEFAULT_CATEGORY,
    DEFAULT_GUIDANCE,
    DEFAULT_LENGTH,
    DEFAULT_MODEL,
    DEFAULT_RESUME_NAME,
    DEFAULT_STYLE,
    DEFAULT_TONE,
    LENGTHS,
    MODELS,
    STYLES,
    TONES,
    TRANSCRIPT_SOURCES,
)
from apps.ezyai.models import EzyAIPreference, EzyAISession


def datetime_to_millis(value) -> int | None:
    if value is None:
        return None
    return int(value.timestamp() * 1000)


class TranscriptLineSerializer(serializers.Serializer):
    t = serializers.IntegerField(min_value=0)
    text = serializers.CharField(allow_blank=True)
    source = serializers.ChoiceField(choices=TRANSCRIPT_SOURCES)


class PreferenceSerializer(serializers.Serializer):
    model = serializers.ChoiceField(choices=MODELS, required=False, default=DEFAULT_MODEL)
    auto_answer = serializers.BooleanField(required=False, default=DEFAULT_AUTO_ANSWER)
    guidance = serializers.CharField(
        required=False, allow_blank=True, default=DEFAULT_GUIDANCE
    )
    style = serializers.ChoiceField(choices=STYLES, required=False, default=DEFAULT_STYLE)
    tone = serializers.ChoiceField(choices=TONES, required=False, default=DEFAULT_TONE)
    length = serializers.ChoiceField(
        choices=LENGTHS, required=False, default=DEFAULT_LENGTH
    )


class PreferenceReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = EzyAIPreference
        fields = ("model", "auto_answer", "guidance", "style", "tone", "length")


class SessionWriteSerializer(serializers.Serializer):
    client_id = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=64
    )
    category = serializers.ChoiceField(
        choices=CATEGORIES, required=False, default=DEFAULT_CATEGORY
    )
    job_link = serializers.CharField(required=False, allow_blank=True, default="")
    company = serializers.CharField(required=False, allow_blank=True, default="")
    role = serializers.CharField(required=False, allow_blank=True, default="")
    job_desc = serializers.CharField(required=False, allow_blank=True, default="")
    resume_name = serializers.CharField(
        required=False, allow_blank=True, default=DEFAULT_RESUME_NAME
    )
    resume_summary = serializers.CharField(required=False, allow_blank=True, default="")
    model = serializers.ChoiceField(choices=MODELS, required=False)
    auto_answer = serializers.BooleanField(required=False)
    guidance = serializers.CharField(required=False, allow_blank=True)
    style = serializers.ChoiceField(choices=STYLES, required=False)
    tone = serializers.ChoiceField(choices=TONES, required=False)
    length = serializers.ChoiceField(choices=LENGTHS, required=False)
    last_question = serializers.CharField(required=False, allow_blank=True, default="")
    last_answer = serializers.CharField(required=False, allow_blank=True, default="")
    transcript = TranscriptLineSerializer(many=True, required=False)

    def validate(self, attrs):
        if self.partial:
            return attrs
        company = (attrs.get("company") or "").strip()
        job_link = (attrs.get("job_link") or "").strip()
        if not company and not job_link:
            raise serializers.ValidationError(
                {"company": "Company is required unless jobLink is provided."}
            )
        return attrs


class SessionPatchSerializer(SessionWriteSerializer):
    def __init__(self, *args, **kwargs):
        kwargs["partial"] = True
        super().__init__(*args, **kwargs)


class LiveUpdateSerializer(serializers.Serializer):
    last_question = serializers.CharField(required=False, allow_blank=True)
    last_answer = serializers.CharField(required=False, allow_blank=True)
    model = serializers.ChoiceField(choices=MODELS, required=False)
    auto_answer = serializers.BooleanField(required=False)


class TranscriptAppendSerializer(serializers.Serializer):
    lines = TranscriptLineSerializer(many=True, allow_empty=False)


class ImportSessionSerializer(serializers.Serializer):
    id = serializers.CharField(max_length=64)
    created_at = serializers.IntegerField(required=False, min_value=0)
    category = serializers.ChoiceField(
        choices=CATEGORIES, required=False, default=DEFAULT_CATEGORY
    )
    job_link = serializers.CharField(required=False, allow_blank=True, default="")
    company = serializers.CharField(required=False, allow_blank=True, default="")
    role = serializers.CharField(required=False, allow_blank=True, default="")
    job_desc = serializers.CharField(required=False, allow_blank=True, default="")
    resume_name = serializers.CharField(
        required=False, allow_blank=True, default=DEFAULT_RESUME_NAME
    )
    resume_summary = serializers.CharField(required=False, allow_blank=True, default="")
    model = serializers.ChoiceField(choices=MODELS, required=False, default=DEFAULT_MODEL)
    auto_answer = serializers.BooleanField(required=False, default=DEFAULT_AUTO_ANSWER)
    guidance = serializers.CharField(
        required=False, allow_blank=True, default=DEFAULT_GUIDANCE
    )
    style = serializers.ChoiceField(choices=STYLES, required=False, default=DEFAULT_STYLE)
    tone = serializers.ChoiceField(choices=TONES, required=False, default=DEFAULT_TONE)
    length = serializers.ChoiceField(
        choices=LENGTHS, required=False, default=DEFAULT_LENGTH
    )
    last_question = serializers.CharField(required=False, allow_blank=True, default="")
    last_answer = serializers.CharField(required=False, allow_blank=True, default="")
    transcript = TranscriptLineSerializer(many=True, required=False)


class ImportStateSerializer(serializers.Serializer):
    sessions = ImportSessionSerializer(many=True, required=False, default=list)
    active_session_id = serializers.CharField(
        required=False, allow_blank=True, allow_null=True
    )
    prefs = PreferenceSerializer(required=False)


class JobLinkSerializer(serializers.Serializer):
    url = serializers.CharField()


class SessionReadSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    created_at = serializers.SerializerMethodField()
    updated_at = serializers.SerializerMethodField()
    resume_url = serializers.SerializerMethodField()
    include_transcript = True

    class Meta:
        model = EzyAISession
        fields = (
            "id",
            "client_id",
            "category",
            "job_link",
            "company",
            "role",
            "job_desc",
            "resume_name",
            "resume_summary",
            "resume_url",
            "model",
            "auto_answer",
            "guidance",
            "style",
            "tone",
            "length",
            "last_question",
            "last_answer",
            "transcript",
            "created_at",
            "updated_at",
        )

    def get_created_at(self, obj):
        return datetime_to_millis(obj.created_at)

    def get_updated_at(self, obj):
        return datetime_to_millis(obj.updated_at)

    def get_resume_url(self, obj):
        if not obj.resume_file:
            return None
        return f"/api/v1/ezyai/sessions/{obj.public_id}/resume/"

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["id"] = str(instance.public_id)
        if not self.context.get("include_transcript", self.include_transcript):
            data.pop("transcript", None)
        if not data.get("client_id"):
            data["client_id"] = None
        return data


class SessionListSerializer(SessionReadSerializer):
    include_transcript = False
