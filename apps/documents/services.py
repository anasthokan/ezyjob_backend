from __future__ import annotations

import re
from pathlib import Path

from django.core.files.base import ContentFile
from django.db.models import Sum
from rest_framework.exceptions import ValidationError

from apps.documents.models import CoverLetterTemplate, Document, DocumentVersion

MAX_BYTES = 10 * 1024 * 1024
CANDIDATE_STORAGE_LIMIT_BYTES = 20 * 1024 * 1024
ALLOWED_DOCUMENT_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/rtf",
    "text/rtf",
    "application/x-rtf",
    "text/plain",
    "application/octet-stream",
}


def get_candidate_storage_usage(*, user) -> dict:
    """Return used / limit / remaining document storage for a candidate."""
    used_bytes = (
        Document.objects.filter(user=user).aggregate(total=Sum("size_bytes"))["total"] or 0
    )
    remaining_bytes = max(CANDIDATE_STORAGE_LIMIT_BYTES - used_bytes, 0)
    return {
        "used_bytes": used_bytes,
        "limit_bytes": CANDIDATE_STORAGE_LIMIT_BYTES,
        "remaining_bytes": remaining_bytes,
        "used_mb": round(used_bytes / (1024 * 1024), 2),
        "limit_mb": round(CANDIDATE_STORAGE_LIMIT_BYTES / (1024 * 1024), 2),
        "remaining_mb": round(remaining_bytes / (1024 * 1024), 2),
    }


def assert_candidate_storage_available(
    *, user, additional_bytes: int, replacing_bytes: int = 0
) -> None:
    """Raise if adding `additional_bytes` would exceed the candidate's 20 MB quota.

    For replace flows, pass the current document's size as `replacing_bytes` so only
    the net increase counts against the quota.
    """
    usage = get_candidate_storage_usage(user=user)
    projected = usage["used_bytes"] - replacing_bytes + additional_bytes
    if projected > CANDIDATE_STORAGE_LIMIT_BYTES:
        available = max(usage["remaining_bytes"] + replacing_bytes, 0)
        available_mb = round(available / (1024 * 1024), 2)
        raise ValidationError(
            {
                "file": (
                    "Document storage limit of 20 MB exceeded. "
                    f"You have {available_mb} MB remaining."
                )
            }
        )


def save_uploaded_document(*, user, upload, document_type="resume", name="", set_as_default=False):
    if upload.size > MAX_BYTES:
        raise ValidationError({"file": "File must be 10 MB or smaller."})
    assert_candidate_storage_available(user=user, additional_bytes=upload.size)
    content_type = getattr(upload, "content_type", "") or "application/octet-stream"
    if content_type not in ALLOWED_DOCUMENT_TYPES:
        raise ValidationError({"file": "Unsupported file type."})
    display_name = name or Path(getattr(upload, "name", "document")).stem
    if set_as_default:
        Document.objects.filter(user=user, document_type=document_type, is_default=True).update(
            is_default=False
        )
    document = Document.objects.create(
        user=user,
        name=display_name,
        document_type=document_type,
        file=upload,
        mime_type=content_type,
        size_bytes=upload.size,
        is_default=set_as_default or not user.documents.filter(document_type=document_type).exists(),
        original_filename=getattr(upload, "name", "")[:255],
    )
    DocumentVersion.objects.create(
        document=document,
        file=document.file,
        mime_type=document.mime_type,
        size_bytes=document.size_bytes,
        version_number=1,
    )
    return document


def replace_document_file(document, upload):
    if upload.size > MAX_BYTES:
        raise ValidationError({"file": "File must be 10 MB or smaller."})
    assert_candidate_storage_available(
        user=document.user,
        additional_bytes=upload.size,
        replacing_bytes=document.size_bytes or 0,
    )
    latest = document.versions.order_by("-version_number").first()
    next_version = (latest.version_number + 1) if latest else 1
    document.file = upload
    document.mime_type = getattr(upload, "content_type", "") or document.mime_type
    document.size_bytes = upload.size
    document.original_filename = getattr(upload, "name", document.original_filename)[:255]
    document.save()
    DocumentVersion.objects.create(
        document=document,
        file=document.file,
        mime_type=document.mime_type,
        size_bytes=document.size_bytes,
        version_number=next_version,
    )
    return document


def duplicate_document(document):
    assert_candidate_storage_available(
        user=document.user, additional_bytes=document.size_bytes or 0
    )
    original = document.file
    original.open("rb")
    content = original.read()
    original.close()
    copy = Document(
        user=document.user,
        name=f"{document.name} copy",
        document_type=document.document_type,
        mime_type=document.mime_type,
        size_bytes=document.size_bytes,
        is_default=False,
        original_filename=document.original_filename,
    )
    filename = Path(document.file.name).name
    copy.file.save(filename, ContentFile(content), save=True)
    DocumentVersion.objects.create(
        document=copy,
        file=copy.file,
        mime_type=copy.mime_type,
        size_bytes=copy.size_bytes,
        version_number=1,
    )
    return copy


PLACEHOLDERS = {
    "hiring_manager_name": "[Hiring Manager Name]",
    "company_name": "[Company Name]",
    "job_title": "[Job Title]",
    "years_of_experience": "[Years of Experience]",
    "key_technical_skill": "[Key Technical Skill]",
}


def render_template(template: CoverLetterTemplate, values: dict) -> str:
    body = template.body
    for key, placeholder in PLACEHOLDERS.items():
        replacement = str(values.get(key, "") or "")
        if replacement:
            body = body.replace(placeholder, replacement)
            body = re.sub(rf"\[{re.escape(key.replace('_', ' '))}\]", replacement, body, flags=re.I)
    return body


def set_default_document(document):
    Document.objects.filter(
        user=document.user, document_type=document.document_type, is_default=True
    ).update(is_default=False)
    document.is_default = True
    document.save(update_fields=["is_default", "updated_at"])
    return document


def set_default_template(template):
    CoverLetterTemplate.objects.filter(user=template.user, is_default=True).update(is_default=False)
    template.is_default = True
    template.save(update_fields=["is_default", "updated_at"])
    return template
