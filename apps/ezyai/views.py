from django.http import FileResponse
from drf_spectacular.utils import extend_schema
from djangorestframework_camel_case.parser import (
    CamelCaseFormParser,
    CamelCaseJSONParser,
    CamelCaseMultiPartParser,
)
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from apps.core.exceptions import NotFoundError
from apps.core.pagination import StandardPageNumberPagination
from apps.core.query import query_get
from apps.core.responses import (
    build_pagination_meta,
    created_response,
    success_response,
)
from apps.ezyai.constants import CATEGORIES
from apps.ezyai.permissions import IsCandidate
from apps.ezyai.serializers import (
    ImportStateSerializer,
    JobLinkSerializer,
    LiveUpdateSerializer,
    PreferenceReadSerializer,
    PreferenceSerializer,
    SessionListSerializer,
    SessionPatchSerializer,
    SessionReadSerializer,
    SessionWriteSerializer,
    TranscriptAppendSerializer,
)
from apps.ezyai.services import (
    append_transcript,
    clear_transcript,
    combined_state,
    create_session,
    delete_session,
    get_or_create_preferences,
    get_owned_session,
    import_local_state,
    list_sessions,
    live_update,
    parse_job_link,
    replace_preferences,
    set_active_session,
    update_session,
)


def _resume_upload(request):
    return request.FILES.get("resume_file") or request.FILES.get("resumeFile")


def _session_payload(session, *, include_transcript=True):
    return SessionReadSerializer(
        session, context={"include_transcript": include_transcript}
    ).data


class SessionListCreateView(APIView):
    permission_classes = [IsCandidate]
    parser_classes = [CamelCaseMultiPartParser, CamelCaseFormParser, CamelCaseJSONParser]

    @extend_schema(tags=["EzyAI"])
    def get(self, request):
        category = (query_get(request, "category") or "").strip().lower() or None
        if category and category not in CATEGORIES:
            raise ValidationError({"category": "Unknown category."})
        status_value = (query_get(request, "status") or "").strip().lower() or None
        if status_value and status_value not in {"active", "past"}:
            raise ValidationError({"status": "Status must be active or past."})
        search = (query_get(request, "q") or "").strip() or None
        queryset, prefs, counts = list_sessions(
            user=request.user,
            category=category,
            status=status_value,
            query=search,
        )
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = SessionListSerializer(page, many=True)
        pagination = paginator.get_pagination_meta()["pagination"]
        return success_response(
            data={
                "sessions": serializer.data,
                "active_session_id": (
                    str(prefs.active_session.public_id)
                    if prefs.active_session_id
                    else None
                ),
                "counts": counts,
            },
            message="Sessions retrieved successfully.",
            meta=build_pagination_meta(
                page=pagination["page"],
                page_size=pagination["page_size"],
                total_records=pagination["total_records"],
            ),
        )

    @extend_schema(tags=["EzyAI"], request=SessionWriteSerializer)
    def post(self, request):
        serializer = SessionWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = create_session(
            user=request.user,
            data=serializer.validated_data,
            upload=_resume_upload(request),
        )
        return created_response(
            data=_session_payload(session),
            message="Session created successfully.",
        )


class SessionDetailView(APIView):
    permission_classes = [IsCandidate]
    parser_classes = [CamelCaseMultiPartParser, CamelCaseFormParser, CamelCaseJSONParser]

    @extend_schema(tags=["EzyAI"])
    def get(self, request, session_id):
        session = get_owned_session(request.user, session_id)
        return success_response(
            data=_session_payload(session),
            message="Session retrieved successfully.",
        )

    @extend_schema(tags=["EzyAI"], request=SessionPatchSerializer)
    def patch(self, request, session_id):
        session = get_owned_session(request.user, session_id)
        serializer = SessionPatchSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        session = update_session(
            session=session,
            data=serializer.validated_data,
            upload=_resume_upload(request),
        )
        return success_response(
            data=_session_payload(session),
            message="Session updated successfully.",
        )

    @extend_schema(tags=["EzyAI"])
    def delete(self, request, session_id):
        session = get_owned_session(request.user, session_id)
        delete_session(session)
        prefs = get_or_create_preferences(request.user)
        return success_response(
            data={
                "active_session_id": (
                    str(prefs.active_session.public_id)
                    if prefs.active_session_id
                    else None
                )
            },
            message="Session deleted successfully.",
        )


class SessionActivateView(APIView):
    permission_classes = [IsCandidate]

    @extend_schema(tags=["EzyAI"])
    def post(self, request, session_id):
        session = get_owned_session(request.user, session_id)
        prefs = set_active_session(request.user, session)
        return success_response(
            data={
                "active_session_id": str(session.public_id),
                "session": _session_payload(session, include_transcript=False),
            },
            message="Active session updated.",
        )


class SessionStateView(APIView):
    permission_classes = [IsCandidate]

    @extend_schema(tags=["EzyAI"])
    def get(self, request):
        return success_response(
            data=combined_state(request.user),
            message="EzyAI state retrieved successfully.",
        )


class PreferenceView(APIView):
    permission_classes = [IsCandidate]

    @extend_schema(tags=["EzyAI"])
    def get(self, request):
        prefs = get_or_create_preferences(request.user)
        return success_response(
            data=PreferenceReadSerializer(prefs).data,
            message="Preferences retrieved successfully.",
        )

    @extend_schema(tags=["EzyAI"], request=PreferenceSerializer)
    def put(self, request):
        serializer = PreferenceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        prefs = replace_preferences(request.user, serializer.validated_data)
        return success_response(
            data=PreferenceReadSerializer(prefs).data,
            message="Preferences updated successfully.",
        )


class TranscriptView(APIView):
    permission_classes = [IsCandidate]

    @extend_schema(tags=["EzyAI"], request=TranscriptAppendSerializer)
    def post(self, request, session_id):
        session = get_owned_session(request.user, session_id)
        serializer = TranscriptAppendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = append_transcript(session, serializer.validated_data["lines"])
        return success_response(
            data=_session_payload(session),
            message="Transcript updated successfully.",
        )

    @extend_schema(tags=["EzyAI"])
    def delete(self, request, session_id):
        session = get_owned_session(request.user, session_id)
        session = clear_transcript(session)
        return success_response(
            data=_session_payload(session),
            message="Transcript cleared successfully.",
        )


class LiveSessionView(APIView):
    permission_classes = [IsCandidate]

    @extend_schema(tags=["EzyAI"], request=LiveUpdateSerializer)
    def patch(self, request, session_id):
        session = get_owned_session(request.user, session_id)
        serializer = LiveUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        session = live_update(session, serializer.validated_data)
        return success_response(
            data=_session_payload(session),
            message="Live session updated successfully.",
        )


class SessionImportView(APIView):
    permission_classes = [IsCandidate]

    @extend_schema(tags=["EzyAI"], request=ImportStateSerializer)
    def post(self, request):
        serializer = ImportStateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        state = import_local_state(user=request.user, data=serializer.validated_data)
        return success_response(
            data=state,
            message="Sessions imported successfully.",
        )


class JobLinkView(APIView):
    permission_classes = [IsCandidate]

    @extend_schema(tags=["EzyAI"], request=JobLinkSerializer)
    def post(self, request):
        serializer = JobLinkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success_response(
            data=parse_job_link(serializer.validated_data["url"]),
            message="Job link parsed successfully.",
        )


class SessionResumeDownloadView(APIView):
    permission_classes = [IsCandidate]

    @extend_schema(tags=["EzyAI"])
    def get(self, request, session_id):
        session = get_owned_session(request.user, session_id)
        if not session.resume_file:
            raise NotFoundError("Resume file not found.")
        return FileResponse(
            session.resume_file.open("rb"),
            as_attachment=True,
            filename=session.resume_original_filename or session.resume_name,
        )
