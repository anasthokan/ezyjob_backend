from django.db.models import Q
from rest_framework import serializers

from apps.applications.models import (
    Application,
    ApplicationContact,
    ApplicationDocument,
    ApplicationNote,
    ApplicationStatus,
    ApplicationStatusHistory,
    Interview,
)
from apps.core.api.fields import PublicIdRelatedField
from apps.documents.models import Document
from apps.jobs.models import Job
from apps.lookups.models import JobType, WorkModel

STATUS_FROM_INPUT = {
    "applied": ApplicationStatus.APPLIED,
    "interviewing": ApplicationStatus.INTERVIEWING,
    "offer": ApplicationStatus.OFFER,
    "rejected": ApplicationStatus.REJECTED,
    "bookmarked": ApplicationStatus.SAVED,
    "bookmarked / saved": ApplicationStatus.SAVED,
    "saved": ApplicationStatus.SAVED,
    "withdrawn": ApplicationStatus.WITHDRAWN,
    "accepted": ApplicationStatus.ACCEPTED,
}
STATUS_TO_LABEL = {
    ApplicationStatus.APPLIED: "Applied",
    ApplicationStatus.INTERVIEWING: "Interviewing",
    ApplicationStatus.OFFER: "Offer",
    ApplicationStatus.REJECTED: "Rejected",
    ApplicationStatus.SAVED: "Bookmarked",
    ApplicationStatus.WITHDRAWN: "Withdrawn",
    ApplicationStatus.ACCEPTED: "Accepted",
}
JOB_TYPE_CODES = {
    "full-time": "FULL_TIME",
    "full time": "FULL_TIME",
    "part-time": "PART_TIME",
    "part time": "PART_TIME",
    "contract": "CONTRACT",
    "internship": "INTERNSHIP",
}
WORK_MODEL_CODES = {
    "remote": "REMOTE",
    "hybrid": "HYBRID",
    "onsite": "ONSITE",
    "on-site": "ONSITE",
    "on site": "ONSITE",
}


def normalize_status(value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        raise serializers.ValidationError("Select an application status.")
    code = STATUS_FROM_INPUT.get(raw.lower())
    if code:
        return code
    upper = raw.upper().replace(" ", "_").replace("-", "_")
    if upper in ApplicationStatus.values:
        return upper
    raise serializers.ValidationError("Select a valid application status.")


def engagement_label(application: Application) -> str:
    if application.job_type_label:
        return application.job_type_label
    if application.job_type_id:
        return application.job_type.name
    if application.work_model_id:
        return application.work_model.name
    return ""


class ApplicationSerializer(serializers.ModelSerializer):
    job_id = PublicIdRelatedField(
        source="job", queryset=Job.objects.all(), required=False, allow_null=True
    )
    job_type_id = PublicIdRelatedField(
        source="job_type",
        queryset=JobType.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    work_model_id = PublicIdRelatedField(
        source="work_model",
        queryset=WorkModel.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    resume_id = PublicIdRelatedField(
        source="resume",
        queryset=Document.objects.all(),
        required=False,
        allow_null=True,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            self.fields["resume_id"].queryset = Document.objects.filter(user=user)
    title = serializers.CharField(required=False, allow_blank=True, write_only=True)
    company = serializers.CharField(required=False, allow_blank=True, write_only=True)
    status = serializers.CharField(required=False, allow_blank=True, write_only=True)
    salary = serializers.CharField(required=False, allow_blank=True, write_only=True)
    contact = serializers.CharField(
        source="contact_info", required=False, allow_blank=True, max_length=255
    )
    date = serializers.DateField(required=False, allow_null=True, write_only=True)
    deadline = serializers.DateField(required=False, allow_null=True, write_only=True)

    class Meta:
        model = Application
        extra_kwargs = {
            "role": {"required": False, "allow_blank": False},
            "company_name": {"required": False, "allow_blank": False},
            "url": {"required": False, "allow_blank": True},
            "status_code": {"required": False},
        }
        fields = (
            "public_id",
            "job_id",
            "role",
            "title",
            "company_name",
            "company",
            "url",
            "job_type_id",
            "work_model_id",
            "job_type_label",
            "location",
            "compensation",
            "salary",
            "status_code",
            "status",
            "applied_on",
            "date",
            "follow_up_on",
            "deadline_on",
            "deadline",
            "notes",
            "resume_id",
            "resume_used",
            "contact",
            "created_at",
            "updated_at",
        )

    def to_internal_value(self, data):
        if hasattr(data, "lists"):
            payload = {key: data.get(key) for key in data}
        else:
            payload = dict(data)
        if payload.get("job_type") not in (None, "") and "job_type_label" not in payload:
            payload["job_type_label"] = payload.pop("job_type")
        if payload.get("title") and not payload.get("role"):
            payload["role"] = payload.get("title")
        payload.pop("title", None)
        if payload.get("company") and not payload.get("company_name"):
            payload["company_name"] = payload.get("company")
        payload.pop("company", None)
        if payload.get("salary") and not payload.get("compensation"):
            payload["compensation"] = payload.get("salary")
        payload.pop("salary", None)
        if "date" in payload and "applied_on" not in payload:
            payload["applied_on"] = payload.get("date") or None
        payload.pop("date", None)
        if "deadline" in payload and "deadline_on" not in payload:
            payload["deadline_on"] = payload.get("deadline") or None
        payload.pop("deadline", None)
        raw_status = payload.get("status") or ""
        if raw_status == "" and payload.get("status_code"):
            raw_status = payload.get("status_code")
        if raw_status not in (None, ""):
            try:
                payload["status_code"] = normalize_status(str(raw_status))
            except serializers.ValidationError as exc:
                raise serializers.ValidationError(
                    {"status": "Select a valid application status."}
                ) from exc
        payload.pop("status", None)
        return super().to_internal_value(payload)

    def validate(self, attrs):
        if self.instance is None:
            errors = {}
            if not (attrs.get("role") or "").strip():
                errors["title"] = "Job title is required."
            if not (attrs.get("company_name") or "").strip():
                errors["company"] = "Company name is required."
            if errors:
                raise serializers.ValidationError(errors)
        label = attrs.get("job_type_label")
        if label:
            job_type, work_model = _resolve_engagement(label)
            if "job_type" not in attrs and job_type is not None:
                attrs["job_type"] = job_type
                attrs["work_model"] = None
            elif "work_model" not in attrs and work_model is not None:
                attrs["work_model"] = work_model
                attrs["job_type"] = None
        return attrs

    def create(self, validated_data):
        resume_in_payload = "resume" in validated_data
        resume_used_in_payload = "resume_used" in validated_data
        application = super().create(validated_data)
        self._sync_resume(
            application,
            resume_in_payload=resume_in_payload,
            resume_used_in_payload=resume_used_in_payload,
        )
        return application

    def update(self, instance, validated_data):
        resume_in_payload = "resume" in validated_data
        resume_used_in_payload = "resume_used" in validated_data
        application = super().update(instance, validated_data)
        if resume_in_payload or resume_used_in_payload:
            self._sync_resume(
                application,
                resume_in_payload=resume_in_payload,
                resume_used_in_payload=resume_used_in_payload,
            )
        return application

    def _sync_resume(self, application, *, resume_in_payload, resume_used_in_payload):
        if resume_in_payload and application.resume_id and not resume_used_in_payload:
            document = application.resume
            application.resume_used = document.original_filename or document.name
            application.save(update_fields=["resume_used", "updated_at"])
        elif resume_used_in_payload:
            application.resume = _match_resume(application.user, application.resume_used)
            application.save(update_fields=["resume", "updated_at"])
        if application.resume_id:
            ApplicationDocument.objects.get_or_create(
                application=application,
                document=application.resume,
                usage_type="RESUME",
            )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.pop("job_type_label", None)
        data["title"] = instance.role
        data["company"] = instance.company_name
        data["status"] = STATUS_TO_LABEL.get(instance.status_code, instance.status_code)
        data["job_type"] = engagement_label(instance)
        data["salary"] = instance.compensation
        data["date"] = instance.applied_on.isoformat() if instance.applied_on else None
        data["deadline"] = instance.deadline_on.isoformat() if instance.deadline_on else None
        if not data.get("resume_used") and instance.resume_id:
            data["resume_used"] = instance.resume.original_filename or instance.resume.name
        return data


def _resolve_engagement(label: str):
    key = (label or "").strip().lower()
    job_type = None
    work_model = None
    job_code = JOB_TYPE_CODES.get(key)
    work_code = WORK_MODEL_CODES.get(key)
    if job_code:
        job_type = JobType.objects.filter(code=job_code, is_active=True).first()
    if work_code:
        work_model = WorkModel.objects.filter(code=work_code, is_active=True).first()
    return job_type, work_model


def _match_resume(user, label: str):
    cleaned = (label or "").strip()
    if not cleaned:
        return None
    match = (
        Document.objects.filter(user=user, document_type="resume")
        .filter(Q(name__iexact=cleaned) | Q(original_filename__iexact=cleaned))
        .first()
    )
    if match is None and cleaned.lower() in {"default resume", "default"}:
        match = Document.objects.filter(
            user=user, document_type="resume", is_default=True
        ).first()
    return match


class StatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationStatusHistory
        fields = ("public_id", "from_status", "to_status", "note", "created_at")


class NoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationNote
        fields = ("public_id", "body", "created_at", "updated_at")


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationContact
        fields = (
            "public_id",
            "type",
            "name",
            "email",
            "phone",
            "company",
            "linkedin_url",
            "notes",
            "created_at",
        )


class InterviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Interview
        fields = (
            "public_id",
            "round_number",
            "round_name",
            "type",
            "starts_at",
            "ends_at",
            "timezone",
            "meeting_url",
            "interviewer_name",
            "status",
            "notes",
            "created_at",
        )


class ApplicationDocumentSerializer(serializers.ModelSerializer):
    document_id = serializers.UUIDField(source="document.public_id", read_only=True)
    name = serializers.CharField(source="document.name", read_only=True)

    class Meta:
        model = ApplicationDocument
        fields = ("public_id", "document_id", "name", "usage_type", "created_at")


class AttachDocumentSerializer(serializers.Serializer):
    document_id = serializers.UUIDField()
    usage_type = serializers.CharField(required=False, default="RESUME")


class BulkStatusSerializer(serializers.Serializer):
    application_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1)
    status_code = serializers.CharField()


class ChangeStatusSerializer(serializers.Serializer):
    status_code = serializers.CharField()
    note = serializers.CharField(required=False, allow_blank=True)
