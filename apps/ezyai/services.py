from __future__ import annotations

import uuid
from datetime import datetime, timezone as dt_timezone
from pathlib import Path
from urllib.parse import urlparse

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.core.exceptions import NotFoundError
from apps.ezyai.constants import (
    ALLOWED_RESUME_CONTENT_TYPES,
    ALLOWED_RESUME_EXTENSIONS,
    DEFAULT_COMPANY,
    DEFAULT_PREFERENCES,
    DEFAULT_RESUME_NAME,
    DEFAULT_ROLE,
    MAX_RESUME_BYTES,
    MAX_TRANSCRIPT_LINES,
    PREFERENCE_FIELDS,
)
from apps.ezyai.models import EzyAIPreference, EzyAISession


def datetime_to_millis(value) -> int | None:
    if value is None:
        return None
    return int(value.timestamp() * 1000)


def millis_to_datetime(value: int):
    return datetime.fromtimestamp(value / 1000, tz=dt_timezone.utc)


def get_or_create_preferences(user) -> EzyAIPreference:
    prefs, _created = EzyAIPreference.objects.get_or_create(
        user=user, defaults=DEFAULT_PREFERENCES
    )
    return prefs


def touch_preferences(prefs: EzyAIPreference) -> None:
    prefs.updated_at = timezone.now()
    prefs.save(update_fields=["updated_at"])


def preference_payload(prefs: EzyAIPreference) -> dict:
    return {
        "model": prefs.model,
        "auto_answer": prefs.auto_answer,
        "guidance": prefs.guidance,
        "style": prefs.style,
        "tone": prefs.tone,
        "length": prefs.length,
    }


def apply_preference_fields(prefs: EzyAIPreference, data: dict) -> EzyAIPreference:
    changed = False
    for field in PREFERENCE_FIELDS:
        if field in data and data[field] is not None:
            setattr(prefs, field, data[field])
            changed = True
    if changed:
        prefs.save()
    return prefs


def replace_preferences(user, data: dict) -> EzyAIPreference:
    prefs = get_or_create_preferences(user)
    for field, default in DEFAULT_PREFERENCES.items():
        setattr(prefs, field, data.get(field, default))
    prefs.save()
    return prefs


def get_owned_session(user, session_id: str) -> EzyAISession:
    queryset = EzyAISession.objects.filter(user=user)
    session = None
    try:
        uuid.UUID(str(session_id))
    except (ValueError, TypeError, AttributeError):
        session = queryset.filter(client_id=str(session_id)).first()
    else:
        session = queryset.filter(public_id=session_id).first()
        if session is None:
            session = queryset.filter(client_id=str(session_id)).first()
    if session is None:
        raise NotFoundError("Session not found.")
    return session


def normalize_company_and_link(company: str, job_link: str) -> tuple[str, str]:
    company = (company or "").strip()
    job_link = (job_link or "").strip()
    if job_link:
        parsed = urlparse(job_link)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValidationError({"job_link": "Enter a valid http or https URL."})
    if not company and not job_link:
        raise ValidationError(
            {"company": "Company is required unless jobLink is provided."}
        )
    if not company:
        company = DEFAULT_COMPANY
    return company, job_link


def cap_transcript(lines: list | None) -> list:
    items = list(lines or [])
    if len(items) > MAX_TRANSCRIPT_LINES:
        return items[-MAX_TRANSCRIPT_LINES:]
    return items


def validate_resume_upload(upload) -> None:
    if upload is None:
        return
    if upload.size > MAX_RESUME_BYTES:
        raise ValidationError({"resume_file": "File must be 10 MB or smaller."})
    extension = Path(getattr(upload, "name", "")).suffix.lower()
    if extension not in ALLOWED_RESUME_EXTENSIONS:
        raise ValidationError(
            {"resume_file": "Resume must be a .pdf, .doc, .docx, or .txt file."}
        )
    content_type = getattr(upload, "content_type", "") or "application/octet-stream"
    if content_type not in ALLOWED_RESUME_CONTENT_TYPES:
        raise ValidationError({"resume_file": "Unsupported file type."})


def delete_resume_file(session: EzyAISession) -> None:
    if session.resume_file:
        session.resume_file.delete(save=False)
        session.resume_file = None
        session.resume_original_filename = ""


def attach_resume(session: EzyAISession, upload) -> None:
    validate_resume_upload(upload)
    delete_resume_file(session)
    session.resume_file.save(upload.name, upload, save=False)
    session.resume_original_filename = Path(upload.name).name
    session.resume_name = Path(upload.name).name


def set_active_session(user, session: EzyAISession | None) -> EzyAIPreference:
    prefs = get_or_create_preferences(user)
    if session is not None and session.user_id != user.id:
        raise NotFoundError("Session not found.")
    prefs.active_session = session
    prefs.save(update_fields=["active_session", "updated_at"])
    return prefs


def reassign_active_after_delete(user) -> None:
    prefs = get_or_create_preferences(user)
    replacement = (
        EzyAISession.objects.filter(user=user).order_by("-created_at").first()
    )
    prefs.active_session = replacement
    prefs.save(update_fields=["active_session", "updated_at"])


def session_defaults_from_prefs(prefs: EzyAIPreference) -> dict:
    return preference_payload(prefs)


def create_session(*, user, data: dict, upload=None) -> EzyAISession:
    prefs = get_or_create_preferences(user)
    defaults = session_defaults_from_prefs(prefs)
    company, job_link = normalize_company_and_link(
        data.get("company", ""), data.get("job_link", "")
    )
    client_id = (data.get("client_id") or "").strip() or None
    if client_id and EzyAISession.objects.filter(user=user, client_id=client_id).exists():
        raise ValidationError({"client_id": "A session with this clientId already exists."})

    session = EzyAISession(
        user=user,
        client_id=client_id,
        category=data.get("category") or defaults.get("category") or "interview",
        job_link=job_link,
        company=company,
        role=(data.get("role") or "").strip(),
        job_desc=data.get("job_desc") or "",
        resume_name=(data.get("resume_name") or "").strip() or DEFAULT_RESUME_NAME,
        resume_summary=data.get("resume_summary") or "",
        model=data.get("model") or defaults["model"],
        auto_answer=defaults["auto_answer"]
        if "auto_answer" not in data
        else data["auto_answer"],
        guidance=defaults["guidance"] if "guidance" not in data else data["guidance"],
        style=data.get("style") or defaults["style"],
        tone=data.get("tone") or defaults["tone"],
        length=data.get("length") or defaults["length"],
        last_question=data.get("last_question") or "",
        last_answer=data.get("last_answer") or "",
        transcript=cap_transcript(data.get("transcript") or []),
    )
    if upload is not None:
        attach_resume(session, upload)
        submitted_name = (data.get("resume_name") or "").strip()
        if submitted_name and submitted_name != DEFAULT_RESUME_NAME:
            session.resume_name = submitted_name
    session.save()
    apply_preference_fields(
        prefs,
        {
            "model": session.model,
            "auto_answer": session.auto_answer,
            "guidance": session.guidance,
            "style": session.style,
            "tone": session.tone,
            "length": session.length,
        },
    )
    set_active_session(user, session)
    return session


EDITABLE_FIELDS = (
    "category",
    "job_link",
    "company",
    "role",
    "job_desc",
    "resume_name",
    "resume_summary",
    "model",
    "auto_answer",
    "guidance",
    "style",
    "tone",
    "length",
    "last_question",
    "last_answer",
    "transcript",
)


def update_session(*, session: EzyAISession, data: dict, upload=None) -> EzyAISession:
    prefs = get_or_create_preferences(session.user)
    company = data["company"] if "company" in data else session.company
    job_link = data["job_link"] if "job_link" in data else session.job_link
    if "company" in data or "job_link" in data:
        company, job_link = normalize_company_and_link(company, job_link)
        session.company = company
        session.job_link = job_link

    for field in EDITABLE_FIELDS:
        if field in {"company", "job_link"}:
            continue
        if field not in data:
            continue
        value = data[field]
        if field == "transcript":
            value = cap_transcript(value)
        if field == "resume_name":
            value = (value or "").strip() or DEFAULT_RESUME_NAME
        setattr(session, field, value)

    if "client_id" in data:
        client_id = (data.get("client_id") or "").strip() or None
        if (
            client_id
            and EzyAISession.objects.filter(user=session.user, client_id=client_id)
            .exclude(pk=session.pk)
            .exists()
        ):
            raise ValidationError(
                {"client_id": "A session with this clientId already exists."}
            )
        session.client_id = client_id

    if upload is not None:
        attach_resume(session, upload)
        if "resume_name" in data:
            session.resume_name = (data.get("resume_name") or "").strip() or session.resume_name
    session.save()

    pref_updates = {field: data[field] for field in PREFERENCE_FIELDS if field in data}
    if pref_updates:
        apply_preference_fields(prefs, pref_updates)
    else:
        touch_preferences(prefs)
    return session


def delete_session(session: EzyAISession) -> None:
    user = session.user
    session_pk = session.pk
    prefs = get_or_create_preferences(user)
    was_active = prefs.active_session_id == session_pk
    delete_resume_file(session)
    session.delete()
    if was_active:
        reassign_active_after_delete(user)
    else:
        touch_preferences(prefs)


def append_transcript(session: EzyAISession, lines: list) -> EzyAISession:
    session.transcript = cap_transcript(list(session.transcript or []) + list(lines))
    session.save(update_fields=["transcript", "updated_at"])
    touch_preferences(get_or_create_preferences(session.user))
    return session


def clear_transcript(session: EzyAISession) -> EzyAISession:
    session.transcript = []
    session.save(update_fields=["transcript", "updated_at"])
    touch_preferences(get_or_create_preferences(session.user))
    return session


def live_update(session: EzyAISession, data: dict) -> EzyAISession:
    update_fields = ["updated_at"]
    for field in ("last_question", "last_answer", "model", "auto_answer"):
        if field in data:
            setattr(session, field, data[field])
            update_fields.append(field)
    session.save(update_fields=update_fields)
    touch_preferences(get_or_create_preferences(session.user))
    return session


def combined_state(user, *, include_id_map: bool = False) -> dict:
    prefs = get_or_create_preferences(user)
    sessions = list(EzyAISession.objects.filter(user=user).order_by("-created_at"))
    from apps.ezyai.serializers import SessionReadSerializer

    payload = {
        "sessions": SessionReadSerializer(
            sessions, many=True, context={"include_transcript": True}
        ).data,
        "active_session_id": (
            str(prefs.active_session.public_id) if prefs.active_session_id else None
        ),
        "prefs": preference_payload(prefs),
        "updated_at": _state_updated_at(prefs, sessions),
    }
    if include_id_map:
        # A list avoids camelCase renderers rewriting client ids such as sess_123.
        payload["id_map"] = [
            {"client_id": session.client_id, "id": str(session.public_id)}
            for session in sessions
            if session.client_id
        ]
    return payload


def _state_updated_at(prefs: EzyAIPreference, sessions: list[EzyAISession]) -> str:
    stamps = [prefs.updated_at]
    stamps.extend(session.updated_at for session in sessions)
    latest = max(stamps) if stamps else timezone.now()
    return latest.isoformat().replace("+00:00", "Z")


def import_local_state(*, user, data: dict) -> dict:
    prefs_data = data.get("prefs") or {}
    imported_sessions = data.get("sessions") or []
    active_client_id = data.get("active_session_id") or None

    with transaction.atomic():
        prefs = get_or_create_preferences(user)
        if prefs_data:
            apply_preference_fields(prefs, prefs_data)

        mapped_active = None
        for item in imported_sessions:
            client_id = str(item["id"]).strip()
            company, job_link = normalize_company_and_link(
                item.get("company", ""), item.get("job_link", "")
            )
            session = EzyAISession.objects.filter(user=user, client_id=client_id).first()
            created = session is None
            if created:
                session = EzyAISession(user=user, client_id=client_id)
            session.category = item.get("category") or "interview"
            session.job_link = job_link
            session.company = company
            session.role = item.get("role") or ""
            session.job_desc = item.get("job_desc") or ""
            session.resume_name = (
                (item.get("resume_name") or "").strip() or DEFAULT_RESUME_NAME
            )
            session.resume_summary = item.get("resume_summary") or ""
            session.model = item.get("model") or DEFAULT_PREFERENCES["model"]
            session.auto_answer = item.get(
                "auto_answer", DEFAULT_PREFERENCES["auto_answer"]
            )
            session.guidance = item.get("guidance") or ""
            session.style = item.get("style") or DEFAULT_PREFERENCES["style"]
            session.tone = item.get("tone") or DEFAULT_PREFERENCES["tone"]
            session.length = item.get("length") or DEFAULT_PREFERENCES["length"]
            session.last_question = item.get("last_question") or ""
            session.last_answer = item.get("last_answer") or ""
            session.transcript = cap_transcript(item.get("transcript") or [])
            session.save()
            created_at_ms = item.get("created_at")
            if created and created_at_ms:
                EzyAISession.objects.filter(pk=session.pk).update(
                    created_at=millis_to_datetime(int(created_at_ms))
                )
                session.refresh_from_db()
            if active_client_id and client_id == str(active_client_id):
                mapped_active = session

        if mapped_active is not None:
            set_active_session(user, mapped_active)
        elif prefs.active_session_id is None:
            newest = EzyAISession.objects.filter(user=user).order_by("-created_at").first()
            if newest is not None:
                set_active_session(user, newest)
        else:
            touch_preferences(prefs)

    return combined_state(user, include_id_map=True)


def parse_job_link(url: str) -> dict:
    raw = (url or "").strip()
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValidationError({"url": "Enter a valid http or https URL."})

    hostname = parsed.hostname or ""
    host_without_www = hostname[4:] if hostname.lower().startswith("www.") else hostname
    first_label = host_without_www.split(".")[0] if host_without_www else ""
    company = first_label.capitalize() if first_label else DEFAULT_COMPANY

    segments = [part for part in parsed.path.split("/") if part]
    if segments:
        role = segments[-1].replace("-", " ").replace("_", " ")
        role = " ".join(word.capitalize() for word in role.split())
    else:
        role = DEFAULT_ROLE

    description = (
        f"Imported from {host_without_www}: Looking for {role} at {company} "
        "with strong execution, system design, and cross-functional collaboration."
    )
    return {
        "company": company,
        "role": role,
        "description": description,
        "job_desc": description,
        "hostname": host_without_www,
        "url": raw,
    }


def list_sessions(*, user, category=None, status=None, query=None):
    prefs = get_or_create_preferences(user)
    queryset = EzyAISession.objects.filter(user=user)
    counts_source = EzyAISession.objects.filter(user=user)
    counts = {
        "all": counts_source.count(),
        "interview": counts_source.filter(category="interview").count(),
        "regular": counts_source.filter(category="regular").count(),
        "mock": counts_source.filter(category="mock").count(),
    }
    if category:
        queryset = queryset.filter(category=category)
    if status == "active":
        if prefs.active_session_id:
            queryset = queryset.filter(pk=prefs.active_session_id)
        else:
            queryset = queryset.none()
    elif status == "past":
        if prefs.active_session_id:
            queryset = queryset.exclude(pk=prefs.active_session_id)
    if query:
        queryset = queryset.filter(
            Q(company__icontains=query) | Q(role__icontains=query)
        )
    return queryset.order_by("-created_at"), prefs, counts
