import django.db.models.deletion
from django.db import migrations, models


PLATFORM = "EzyjobPortal"


def forwards_migrate_employer_jobs(apps, schema_editor):
    EmployerJobPost = apps.get_model("employers", "EmployerJobPost")
    Job = apps.get_model("jobs", "Job")
    JobApplicant = apps.get_model("employers", "JobApplicant")
    CompanyProfile = apps.get_model("employers", "CompanyProfile")

    company_names = dict(CompanyProfile.objects.values_list("id", "name"))
    id_map: dict[int, int] = {}

    for post in EmployerJobPost.objects.all().iterator():
        source_id = f"{PLATFORM}-{post.public_id}"
        e_verified = "yes" if post.e_verify else "no"
        is_active = post.status == "active"
        company_name = company_names.get(post.company_id, "") or ""

        if Job.objects.filter(public_id=post.public_id).exists():
            existing = Job.objects.get(public_id=post.public_id)
            if (
                Job.objects.filter(source_id=source_id)
                .exclude(pk=existing.pk)
                .exists()
            ):
                source_id = f"{source_id}-migrated-{post.pk}"
            existing.platform = PLATFORM
            existing.source_id = source_id
            existing.employer_company_id = post.company_id
            existing.posted_by_id = post.posted_by_id
            existing.status = post.status or "draft"
            existing.work_mode = post.work_mode or ""
            existing.employment_type = post.employment_type or ""
            existing.experience_level = post.experience_level or ""
            existing.salary_min = post.salary_min
            existing.salary_max = post.salary_max
            existing.currency = post.currency or "USD"
            existing.h1b_available = post.h1b_available
            existing.requires_clearance = post.requires_clearance
            existing.e_verified = e_verified
            existing.department = getattr(post, "department", "") or ""
            existing.rejection_reason = getattr(post, "rejection_reason", "") or ""
            existing.reviewed_at = getattr(post, "reviewed_at", None)
            existing.reviewed_by_id = getattr(post, "reviewed_by_id", None)
            existing.closed_at = post.closed_at
            existing.is_active = is_active
            existing.country_id = post.country_id
            existing.region_id = post.region_id
            if post.application_url and not existing.url:
                existing.url = post.application_url
            if company_name and not existing.company:
                existing.company = company_name
            if post.title:
                existing.title = post.title
            if post.description:
                existing.description = post.description
            if post.location:
                existing.location = post.location
            if post.posted_at and not existing.posted_at:
                existing.posted_at = post.posted_at
            skills = getattr(post, "skills", None) or []
            if skills and not existing.skills:
                existing.skills = skills
            existing.save()
            id_map[post.pk] = existing.pk
            continue

        if Job.objects.filter(source_id=source_id).exists():
            source_id = f"{source_id}-migrated-{post.pk}"

        job = Job.objects.create(
            public_id=post.public_id,
            source_id=source_id,
            platform=PLATFORM,
            title=post.title,
            description=post.description or "",
            location=post.location or "",
            company=company_name,
            employer_company_id=post.company_id,
            posted_by_id=post.posted_by_id,
            country_id=post.country_id,
            region_id=post.region_id,
            work_mode=post.work_mode or "",
            employment_type=post.employment_type or "",
            experience_level=post.experience_level or "",
            salary_min=post.salary_min,
            salary_max=post.salary_max,
            currency=post.currency or "USD",
            h1b_available=post.h1b_available,
            requires_clearance=post.requires_clearance,
            e_verified=e_verified,
            status=post.status or "draft",
            department=getattr(post, "department", "") or "",
            skills=getattr(post, "skills", None) or [],
            rejection_reason=getattr(post, "rejection_reason", "") or "",
            reviewed_at=getattr(post, "reviewed_at", None),
            reviewed_by_id=getattr(post, "reviewed_by_id", None),
            url=post.application_url or "",
            posted_at=post.posted_at,
            closed_at=post.closed_at,
            is_active=is_active,
        )
        Job.objects.filter(pk=job.pk).update(
            created_at=post.created_at,
            updated_at=post.updated_at,
        )
        id_map[post.pk] = job.pk

    for applicant in JobApplicant.objects.all().iterator():
        new_job_id = id_map.get(applicant.job_id)
        if new_job_id is None:
            applicant.delete()
            continue
        applicant.migrated_job_id = new_job_id
        applicant.save(update_fields=["migrated_job_id"])


def backwards_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("employers", "0003_admin_employer_fields"),
        ("jobs", "0005_unify_employer_jobs_into_jobs"),
    ]

    operations = [
        migrations.AlterUniqueTogether(
            name="jobapplicant",
            unique_together=set(),
        ),
        migrations.AddField(
            model_name="jobapplicant",
            name="migrated_job",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="migrated_applicants",
                to="jobs.job",
            ),
        ),
        migrations.RunPython(forwards_migrate_employer_jobs, backwards_noop),
        migrations.RemoveField(
            model_name="jobapplicant",
            name="job",
        ),
        migrations.RenameField(
            model_name="jobapplicant",
            old_name="migrated_job",
            new_name="job",
        ),
        migrations.AlterField(
            model_name="jobapplicant",
            name="job",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="applicants",
                to="jobs.job",
            ),
        ),
        migrations.AlterUniqueTogether(
            name="jobapplicant",
            unique_together={("job", "candidate")},
        ),
        migrations.DeleteModel(
            name="EmployerJobPost",
        ),
    ]
