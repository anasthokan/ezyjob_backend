from apps.core.api.routing import slash_path
from apps.documents.views import (
    DocumentBulkDeleteView,
    DocumentDetailView,
    DocumentDownloadView,
    DocumentDuplicateView,
    DocumentListCreateView,
    DocumentReplaceView,
    DocumentSetDefaultView,
    DocumentVersionsView,
    ResumeListCreateView,
    TemplateDetailView,
    TemplateListCreateView,
    TemplateRenderView,
    TemplateSetDefaultView,
)

document_urlpatterns = [
    *slash_path("", DocumentListCreateView.as_view(), name="documents"),
    *slash_path("bulk-delete", DocumentBulkDeleteView.as_view(), name="documents-bulk-delete"),
    *slash_path("resumes", ResumeListCreateView.as_view(), name="documents-resumes"),
    *slash_path(
        "resumes/<uuid:public_id>",
        DocumentDetailView.as_view(),
        name="documents-resume-detail",
    ),
    *slash_path(
        "resumes/<uuid:public_id>/download",
        DocumentDownloadView.as_view(),
        name="documents-resume-download",
    ),
    *slash_path(
        "resumes/<uuid:public_id>/preview",
        DocumentDownloadView.as_view(),
        name="documents-resume-preview",
    ),
    *slash_path(
        "resumes/<uuid:public_id>/duplicate",
        DocumentDuplicateView.as_view(),
        name="documents-resume-duplicate",
    ),
    *slash_path(
        "resumes/<uuid:public_id>/default",
        DocumentSetDefaultView.as_view(),
        name="documents-resume-default",
    ),
    *slash_path("<uuid:public_id>", DocumentDetailView.as_view(), name="document-detail"),
    *slash_path("<uuid:public_id>/replace", DocumentReplaceView.as_view(), name="document-replace"),
    *slash_path(
        "<uuid:public_id>/duplicate",
        DocumentDuplicateView.as_view(),
        name="document-duplicate",
    ),
    *slash_path(
        "<uuid:public_id>/set-default",
        DocumentSetDefaultView.as_view(),
        name="document-set-default",
    ),
    *slash_path(
        "<uuid:public_id>/default",
        DocumentSetDefaultView.as_view(),
        name="document-default",
    ),
    *slash_path(
        "<uuid:public_id>/versions",
        DocumentVersionsView.as_view(),
        name="document-versions",
    ),
    *slash_path(
        "<uuid:public_id>/download",
        DocumentDownloadView.as_view(),
        name="document-download",
    ),
    *slash_path(
        "<uuid:public_id>/preview",
        DocumentDownloadView.as_view(),
        name="document-preview",
    ),
]

template_urlpatterns = [
    *slash_path("", TemplateListCreateView.as_view(), name="cover-letter-templates"),
    *slash_path(
        "<uuid:public_id>", TemplateDetailView.as_view(), name="cover-letter-template-detail"
    ),
    *slash_path(
        "<uuid:public_id>/render",
        TemplateRenderView.as_view(),
        name="cover-letter-template-render",
    ),
    *slash_path(
        "<uuid:public_id>/set-default",
        TemplateSetDefaultView.as_view(),
        name="cover-letter-template-set-default",
    ),
    *slash_path(
        "<uuid:public_id>/default",
        TemplateSetDefaultView.as_view(),
        name="cover-letter-template-default",
    ),
    *slash_path(
        "<uuid:public_id>/duplicate",
        TemplateDetailView.as_view(),
        name="cover-letter-template-duplicate",
    ),
]
