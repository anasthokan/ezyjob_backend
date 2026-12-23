from uuid import UUID

from django.db.models import Q
from django.utils import timezone

from apps.applications.models import Application, ApplicationDocument, ApplicationStatusHistory
from apps.core.exceptions import NotFoundError
from apps.documents.models import Document
from apps.jobs.models import Job


def record_status(application, to_status, *, note="", from_status=None):
    previous = from_status if from_status is not None else application.status_code
    if previous != to_status:
        ApplicationStatusHistory.objects.create(
            application=application,
            from_status=previous or "",
            to_status=to_status,
            note=note or "",
        )
        application.status_code = to_status
        application.save(update_fields=["status_code", "updated_at"])
    elif note:
        ApplicationStatusHistory.objects.create(
            application=application,
            from_status=previous or "",
            to_status=to_status,
            note=note,
        )
    return application


def owned_application(user, public_id) -> Application:
    obj = Application.objects.filter(user=user, public_id=public_id).first()
    if obj is None:
        raise NotFoundError("Application not found.")
    return obj


def create_application_from_job(*, user, job: Job, resume_id=None, cover_letter_id=None):
    existing = Application.objects.filter(user=user, job=job).first()
    if existing:
        return existing
    resume = None
    if resume_id:
        resume = Document.objects.filter(user=user, public_id=resume_id).first()
    application = Application.objects.create(
        user=user,
        job=job,
        role=job.title,
        company_name=job.display_company_name,
        url=job.url,
        location=job.location,
        compensation="",
        status_code="APPLIED",
        applied_on=timezone.now().date(),
        resume=resume,
    )
    record_status(application, "APPLIED", from_status="")
    if resume:
        ApplicationDocument.objects.get_or_create(
            application=application, document=resume, usage_type="RESUME"
        )
    if cover_letter_id:
        cover = Document.objects.filter(user=user, public_id=cover_letter_id).first()
        if cover:
            ApplicationDocument.objects.get_or_create(
                application=application, document=cover, usage_type="COVER_LETTER"
            )
    return application


def application_queryset(user, request=None):
    qs = Application.objects.filter(user=user)
    if request is None:
        return qs
    from apps.core.query import query_get

    search = query_get(request, "search")
    if search:
        qs = qs.filter(
            Q(role__icontains=search)
            | Q(company_name__icontains=search)
            | Q(location__icontains=search)
        )
    status_code = query_get(request, "status", "status_code", "statusCode")
    if status_code:
        from rest_framework.exceptions import ValidationError

        from apps.applications.serializers import normalize_status

        try:
            qs = qs.filter(status_code=normalize_status(status_code))
        except ValidationError:
            qs = qs.none()
    job_type = query_get(request, "job_type", "jobType")
    if job_type:
        engagement = (
            Q(job_type_label__iexact=job_type)
            | Q(job_type__code__iexact=job_type)
            | Q(work_model__code__iexact=job_type)
        )
        try:
            UUID(str(job_type))
        except ValueError:
            pass
        else:
            engagement |= Q(job_type__public_id=job_type)
        qs = qs.filter(engagement)
    date_from = query_get(request, "date_from", "dateFrom")
    if date_from:
        qs = qs.filter(applied_on__gte=date_from)
    date_to = query_get(request, "date_to", "dateTo")
    if date_to:
        qs = qs.filter(applied_on__lte=date_to)
    sort = query_get(request, "sort") or "newest"
    if sort == "oldest":
        qs = qs.order_by("created_at")
    else:
        qs = qs.order_by("-created_at")
    return qs
