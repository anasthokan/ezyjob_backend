from django.http import FileResponse
from drf_spectacular.utils import extend_schema
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.core.exceptions import NotFoundError
from apps.core.pagination import StandardPageNumberPagination
from apps.core.query import query_bool, query_get
from apps.core.responses import created_response, success_response
from apps.documents.models import CoverLetterTemplate, Document
from apps.documents.serializers import (
    BulkDeleteSerializer,
    CoverLetterTemplateSerializer,
    DocumentSerializer,
    DocumentVersionSerializer,
    RenderTemplateSerializer,
)
from apps.documents.services import (
    duplicate_document,
    get_candidate_storage_usage,
    render_template,
    replace_document_file,
    save_uploaded_document,
    set_default_document,
    set_default_template,
)


def _storage_meta(user) -> dict:
    return {"storage": get_candidate_storage_usage(user=user)}


def _doc(user, public_id) -> Document:
    obj = Document.objects.filter(user=user, public_id=public_id).first()
    if obj is None:
        raise NotFoundError("Document not found.")
    return obj


def _template(user, public_id) -> CoverLetterTemplate:
    obj = CoverLetterTemplate.objects.filter(user=user, public_id=public_id).first()
    if obj is None:
        raise NotFoundError("Template not found.")
    return obj


class DocumentListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    forced_document_type: str | None = None

    @extend_schema(tags=["Documents"])
    def get(self, request):
        qs = Document.objects.filter(user=request.user)
        search = query_get(request, "search")
        if search:
            qs = qs.filter(name__icontains=search)
        document_type = self.forced_document_type or query_get(
            request, "document_type", "documentType"
        )
        if document_type:
            qs = qs.filter(document_type__iexact=document_type)
        if query_bool(request, "default") is True:
            qs = qs.filter(is_default=True)
        if query_bool(request, "pdf") is True:
            qs = qs.filter(mime_type="application/pdf")
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = DocumentSerializer(page, many=True, context={"request": request})
        response = paginator.get_paginated_response(serializer.data)
        meta = response.data.get("meta") or {}
        meta.update(_storage_meta(request.user))
        response.data["meta"] = meta
        return response

    @extend_schema(tags=["Documents"])
    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"file": "A file is required."})
        set_as_default = str(
            request.data.get("setAsDefault") or request.data.get("set_as_default") or ""
        ).lower() in {"1", "true", "yes"}
        document = save_uploaded_document(
            user=request.user,
            upload=upload,
            document_type=self.forced_document_type
            or request.data.get("documentType")
            or request.data.get("document_type")
            or "resume",
            name=request.data.get("name") or "",
            set_as_default=set_as_default,
        )
        return created_response(
            data=DocumentSerializer(document).data,
            meta=_storage_meta(request.user),
        )


class ResumeListCreateView(DocumentListCreateView):
    forced_document_type = "resume"


class DocumentBulkDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Documents"], request=BulkDeleteSerializer)
    def post(self, request):
        serializer = BulkDeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        docs = Document.objects.filter(
            user=request.user, public_id__in=serializer.validated_data["document_ids"]
        )
        count = docs.count()
        docs.delete()
        return success_response(
            data={"deleted": count},
            message="Documents deleted successfully.",
            meta=_storage_meta(request.user),
        )


class DocumentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Documents"])
    def get(self, request, public_id):
        return success_response(
            data=DocumentSerializer(_doc(request.user, public_id)).data,
            message="Document retrieved successfully.",
        )

    @extend_schema(tags=["Documents"])
    def patch(self, request, public_id):
        document = _doc(request.user, public_id)
        name = request.data.get("name")
        if name:
            document.name = name
            document.save(update_fields=["name", "updated_at"])
        return success_response(
            data=DocumentSerializer(document).data, message="Document updated successfully."
        )

    @extend_schema(tags=["Documents"])
    def delete(self, request, public_id):
        _doc(request.user, public_id).delete()
        return success_response(
            data={},
            message="Document deleted successfully.",
            meta=_storage_meta(request.user),
        )


class DocumentReplaceView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(tags=["Documents"])
    def post(self, request, public_id):
        upload = request.FILES.get("file")
        if upload is None:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"file": "A file is required."})
        document = replace_document_file(_doc(request.user, public_id), upload)
        return success_response(
            data=DocumentSerializer(document).data,
            message="Document file replaced.",
            meta=_storage_meta(request.user),
        )


class DocumentDuplicateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Documents"])
    def post(self, request, public_id):
        copy = duplicate_document(_doc(request.user, public_id))
        return created_response(
            data=DocumentSerializer(copy).data,
            message="Document duplicated.",
            meta=_storage_meta(request.user),
        )


class DocumentSetDefaultView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Documents"])
    def post(self, request, public_id):
        document = set_default_document(_doc(request.user, public_id))
        return success_response(
            data=DocumentSerializer(document).data, message="Default document updated."
        )


class DocumentVersionsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Documents"])
    def get(self, request, public_id):
        document = _doc(request.user, public_id)
        return success_response(
            data=DocumentVersionSerializer(document.versions.all(), many=True).data,
            message="Versions retrieved successfully.",
        )


class DocumentDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Documents"])
    def get(self, request, public_id):
        document = _doc(request.user, public_id)
        return FileResponse(
            document.file.open("rb"),
            as_attachment=True,
            filename=document.original_filename or document.name,
        )


class TemplateListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Cover Letters"])
    def get(self, request):
        items = CoverLetterTemplate.objects.filter(user=request.user)
        return success_response(
            data=CoverLetterTemplateSerializer(items, many=True).data,
            message="Templates retrieved successfully.",
        )

    @extend_schema(tags=["Cover Letters"], request=CoverLetterTemplateSerializer)
    def post(self, request):
        serializer = CoverLetterTemplateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return created_response(data=serializer.data)


class TemplateDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Cover Letters"])
    def get(self, request, public_id):
        return success_response(
            data=CoverLetterTemplateSerializer(_template(request.user, public_id)).data,
            message="Template retrieved successfully.",
        )

    @extend_schema(tags=["Cover Letters"], request=CoverLetterTemplateSerializer)
    def patch(self, request, public_id):
        serializer = CoverLetterTemplateSerializer(
            _template(request.user, public_id), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Template updated successfully.")

    @extend_schema(tags=["Cover Letters"])
    def delete(self, request, public_id):
        _template(request.user, public_id).delete()
        return success_response(data={}, message="Template deleted successfully.")


class TemplateRenderView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Cover Letters"], request=RenderTemplateSerializer)
    def post(self, request, public_id):
        serializer = RenderTemplateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        template = _template(request.user, public_id)
        rendered = render_template(template, serializer.validated_data)
        return success_response(data={"body": rendered}, message="Template rendered.")


class TemplateSetDefaultView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Cover Letters"])
    def post(self, request, public_id):
        template = set_default_template(_template(request.user, public_id))
        return success_response(
            data=CoverLetterTemplateSerializer(template).data,
            message="Default template updated.",
        )
