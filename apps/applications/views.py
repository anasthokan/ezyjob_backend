from datetime import timedelta

from django.db.models import Count
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.applications.models import (
    Application,
    ApplicationContact,
    ApplicationDocument,
    ApplicationNote,
    Interview,
)
from apps.applications.serializers import (
    ApplicationDocumentSerializer,
    ApplicationSerializer,
    AttachDocumentSerializer,
    BulkStatusSerializer,
    ChangeStatusSerializer,
    ContactSerializer,
    InterviewSerializer,
    NoteSerializer,
    StatusHistorySerializer,
)
from apps.applications.services import (
    application_queryset,
    owned_application,
    record_status,
)
from apps.core.exceptions import NotFoundError
from apps.core.pagination import StandardPageNumberPagination
from apps.core.responses import created_response, success_response
from apps.documents.models import Document


class ApplicationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request):
        qs = application_queryset(request.user, request).select_related(
            "job_type", "work_model", "resume"
        )
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        return paginator.get_paginated_response(ApplicationSerializer(page, many=True).data)

    @extend_schema(tags=["Applications"], request=ApplicationSerializer)
    def post(self, request):
        serializer = ApplicationSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        application = serializer.save(user=request.user)
        record_status(application, application.status_code, from_status="")
        return created_response(data=ApplicationSerializer(application).data)


class ApplicationKanbanView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request):
        columns = []
        from apps.applications.models import ApplicationStatus

        for code, label in ApplicationStatus.choices:
            items = Application.objects.filter(user=request.user, status_code=code)
            columns.append(
                {
                    "status_code": code,
                    "label": label,
                    "count": items.count(),
                    "applications": ApplicationSerializer(items, many=True).data,
                }
            )
        return success_response(data={"columns": columns}, message="Kanban board retrieved.")


class ApplicationStatsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request):
        qs = Application.objects.filter(user=request.user)
        by_status = dict(
            qs.values_list("status_code").annotate(c=Count("id")).values_list("status_code", "c")
        )
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_start = today.replace(day=1)
        return success_response(
            data={
                "total": qs.count(),
                "today": qs.filter(created_at__date=today).count(),
                "this_week": qs.filter(created_at__date__gte=week_ago).count(),
                "this_month": qs.filter(created_at__date__gte=month_start).count(),
                "interviews": by_status.get("INTERVIEWING", 0),
                "offers": by_status.get("OFFER", 0) + by_status.get("ACCEPTED", 0),
                "rejected": by_status.get("REJECTED", 0),
                "by_status": by_status,
            },
            message="Application stats retrieved.",
        )


class ApplicationStatusesView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request):  # noqa: ARG002
        from apps.applications.models import ApplicationStatus

        return success_response(
            data=[
                {"code": code, "label": label} for code, label in ApplicationStatus.choices
            ],
            message="Application statuses retrieved.",
        )


class ApplicationDailyStatsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request):
        today = timezone.now().date()
        count = Application.objects.filter(user=request.user, created_at__date=today).count()
        return success_response(data={"date": str(today), "count": count})


class ApplicationWeeklyStatsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request):
        week_ago = timezone.now().date() - timedelta(days=7)
        count = Application.objects.filter(
            user=request.user, created_at__date__gte=week_ago
        ).count()
        return success_response(data={"from": str(week_ago), "count": count})


class ApplicationMonthlyStatsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request):
        month_start = timezone.now().date().replace(day=1)
        count = Application.objects.filter(
            user=request.user, created_at__date__gte=month_start
        ).count()
        return success_response(data={"from": str(month_start), "count": count})


class ManualApplicationView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"], request=ApplicationSerializer)
    def post(self, request):
        serializer = ApplicationSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        application = serializer.save(user=request.user)
        record_status(application, application.status_code, from_status="")
        return created_response(data=ApplicationSerializer(application).data)


class PipelineStatsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request):
        qs = Application.objects.filter(user=request.user)
        total = qs.count() or 1
        by_status = dict(qs.values_list("status_code").annotate(c=Count("id")).values_list("status_code", "c"))
        pipeline = [
            {
                "status_code": code,
                "count": by_status.get(code, 0),
                "rate": round(by_status.get(code, 0) / total, 4),
            }
            for code, _label in __import__(
                "apps.applications.models", fromlist=["ApplicationStatus"]
            ).ApplicationStatus.choices
        ]
        return success_response(data={"pipeline": pipeline}, message="Pipeline stats retrieved.")


class BulkStatusView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"], request=BulkStatusSerializer)
    def post(self, request):
        serializer = BulkStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        apps = Application.objects.filter(
            user=request.user, public_id__in=serializer.validated_data["application_ids"]
        )
        updated = 0
        for application in apps:
            record_status(application, serializer.validated_data["status_code"])
            updated += 1
        return success_response(data={"updated": updated}, message="Statuses updated.")


class ApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request, public_id):
        return success_response(
            data=ApplicationSerializer(owned_application(request.user, public_id)).data,
            message="Application retrieved successfully.",
        )

    @extend_schema(tags=["Applications"], request=ApplicationSerializer)
    def patch(self, request, public_id):
        application = owned_application(request.user, public_id)
        previous_status = application.status_code
        serializer = ApplicationSerializer(
            application, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        application = serializer.save()
        if application.status_code != previous_status:
            record_status(application, application.status_code, from_status=previous_status)
        return success_response(
            data=ApplicationSerializer(application).data,
            message="Application updated successfully.",
        )

    @extend_schema(tags=["Applications"])
    def delete(self, request, public_id):
        owned_application(request.user, public_id).delete()
        return success_response(data={}, message="Application deleted successfully.")


class ApplicationStatusView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"], request=ChangeStatusSerializer)
    def patch(self, request, public_id):
        serializer = ChangeStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = owned_application(request.user, public_id)
        record_status(
            application,
            serializer.validated_data["status_code"],
            note=serializer.validated_data.get("note", ""),
        )
        return success_response(
            data=ApplicationSerializer(application).data, message="Status updated."
        )


class StatusHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request, public_id):
        application = owned_application(request.user, public_id)
        return success_response(
            data=StatusHistorySerializer(application.status_history.all(), many=True).data,
            message="Status history retrieved.",
        )


class NoteListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request, public_id):
        application = owned_application(request.user, public_id)
        return success_response(
            data=NoteSerializer(application.note_items.all(), many=True).data,
            message="Notes retrieved successfully.",
        )

    @extend_schema(tags=["Applications"], request=NoteSerializer)
    def post(self, request, public_id):
        application = owned_application(request.user, public_id)
        serializer = NoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(application=application)
        return created_response(data=serializer.data)


class NoteDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, user, application_id, note_id):
        application = owned_application(user, application_id)
        note = application.note_items.filter(public_id=note_id).first()
        if note is None:
            raise NotFoundError("Note not found.")
        return note

    @extend_schema(tags=["Applications"], request=NoteSerializer)
    def patch(self, request, public_id, note_id):
        serializer = NoteSerializer(
            self._get(request.user, public_id, note_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Note updated successfully.")

    @extend_schema(tags=["Applications"])
    def delete(self, request, public_id, note_id):
        self._get(request.user, public_id, note_id).delete()
        return success_response(data={}, message="Note deleted successfully.")


class ContactListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request, public_id):
        application = owned_application(request.user, public_id)
        return success_response(
            data=ContactSerializer(application.contacts.all(), many=True).data,
            message="Contacts retrieved successfully.",
        )

    @extend_schema(tags=["Applications"], request=ContactSerializer)
    def post(self, request, public_id):
        application = owned_application(request.user, public_id)
        serializer = ContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(application=application)
        return created_response(data=serializer.data)


class ContactDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, user, application_id, contact_id):
        application = owned_application(user, application_id)
        contact = application.contacts.filter(public_id=contact_id).first()
        if contact is None:
            raise NotFoundError("Contact not found.")
        return contact

    @extend_schema(tags=["Applications"], request=ContactSerializer)
    def patch(self, request, public_id, contact_id):
        serializer = ContactSerializer(
            self._get(request.user, public_id, contact_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Contact updated successfully.")

    @extend_schema(tags=["Applications"])
    def delete(self, request, public_id, contact_id):
        self._get(request.user, public_id, contact_id).delete()
        return success_response(data={}, message="Contact deleted successfully.")


class InterviewListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request, public_id):
        application = owned_application(request.user, public_id)
        return success_response(
            data=InterviewSerializer(application.interviews.all(), many=True).data,
            message="Interviews retrieved successfully.",
        )

    @extend_schema(tags=["Applications"], request=InterviewSerializer)
    def post(self, request, public_id):
        application = owned_application(request.user, public_id)
        serializer = InterviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(application=application, user=request.user)
        return created_response(data=serializer.data)


class InterviewDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, user, public_id):
        interview = Interview.objects.filter(user=user, public_id=public_id).first()
        if interview is None:
            raise NotFoundError("Interview not found.")
        return interview

    @extend_schema(tags=["Applications"])
    def get(self, request, public_id):
        return success_response(
            data=InterviewSerializer(self._get(request.user, public_id)).data,
            message="Interview retrieved successfully.",
        )

    @extend_schema(tags=["Applications"], request=InterviewSerializer)
    def patch(self, request, public_id):
        serializer = InterviewSerializer(
            self._get(request.user, public_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Interview updated successfully.")

    @extend_schema(tags=["Applications"])
    def delete(self, request, public_id):
        self._get(request.user, public_id).delete()
        return success_response(data={}, message="Interview deleted successfully.")


class ApplicationDocumentListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def get(self, request, public_id):
        application = owned_application(request.user, public_id)
        return success_response(
            data=ApplicationDocumentSerializer(application.attached_documents.all(), many=True).data,
            message="Application documents retrieved.",
        )

    @extend_schema(tags=["Applications"], request=AttachDocumentSerializer)
    def post(self, request, public_id):
        application = owned_application(request.user, public_id)
        serializer = AttachDocumentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = Document.objects.filter(
            user=request.user, public_id=serializer.validated_data["document_id"]
        ).first()
        if document is None:
            raise NotFoundError("Document not found.")
        link, _ = ApplicationDocument.objects.get_or_create(
            application=application,
            document=document,
            usage_type=serializer.validated_data.get("usage_type") or "RESUME",
        )
        return created_response(data=ApplicationDocumentSerializer(link).data)


class ApplicationDocumentDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Applications"])
    def delete(self, request, public_id, document_id):
        application = owned_application(request.user, public_id)
        link = application.attached_documents.filter(public_id=document_id).first()
        if link is None:
            raise NotFoundError("Application document not found.")
        link.delete()
        return success_response(data={}, message="Document detached.")
