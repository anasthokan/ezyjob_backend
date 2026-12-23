import re

from django.core.files.base import ContentFile

from apps.documents.models import Document
from apps.jobs.models import Company, Job
from apps.tools.models import ATSAnalysis, Conversion


def _tokenize(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-zA-Z][a-zA-Z0-9+#.]{2,}", (text or "").lower())}


def run_ats_analysis(*, user, document_id=None, job_id=None, job_title="", job_description=""):
    document = None
    if document_id:
        document = Document.objects.filter(user=user, public_id=document_id).first()
    job = None
    if job_id:
        job = Job.objects.filter(public_id=job_id).first()
        if job and not job_description:
            job_description = job.description
        if job and not job_title:
            job_title = job.title
    resume_text = ""
    if document and document.file:
        try:
            document.file.open("rb")
            raw = document.file.read()
            document.file.close()
            resume_text = raw.decode("utf-8", errors="ignore")
        except Exception:
            resume_text = document.name
    resume_tokens = _tokenize(resume_text or (document.name if document else ""))
    job_tokens = _tokenize(f"{job_title} {job_description}")
    if not job_tokens:
        job_tokens = {"python", "django", "api"}
    matched = sorted(resume_tokens & job_tokens)
    missing = sorted(job_tokens - resume_tokens)[:20]
    score = int(round(100 * len(matched) / max(len(job_tokens), 1)))
    return ATSAnalysis.objects.create(
        user=user,
        document=document,
        job=job,
        job_title=job_title or "",
        job_description=job_description or "",
        status="COMPLETED",
        score=min(score, 100),
        matched_keywords=matched[:30],
        missing_keywords=missing,
        summary=f"Resume matches {score}% of extracted job keywords.",
    )


def run_conversion(*, user, document, conversion_type: str) -> Conversion:
    document.file.open("rb")
    content = document.file.read()
    document.file.close()
    conversion = Conversion(
        user=user,
        document=document,
        conversion_type=conversion_type,
        status="COMPLETED",
    )
    suffix = ".docx" if "DOCX" in conversion_type.upper() else ".pdf"
    conversion.output_file.save(
        f"{document.public_id}{suffix}", ContentFile(content), save=True
    )
    return conversion


def sponsorship_check(*, query="", company_id=None) -> dict:
    company = None
    if company_id:
        company = Company.objects.filter(public_id=company_id).first()
    if company is None and query:
        company = Company.objects.filter(name__icontains=query).first()
    if company is None:
        return {
            "query": query,
            "found": False,
            "h1b_sponsor": False,
            "notes": "No matching company was found.",
        }
    return {
        "query": query,
        "found": True,
        "company_id": str(company.public_id),
        "name": company.name,
        "h1b_sponsor": company.h1b_sponsor,
        "notes": company.sponsorship_notes,
    }
