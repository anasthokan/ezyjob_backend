import django.db.models.deletion
from django.db import migrations, models


def forwards_copy_legacy_job_fields(apps, schema_editor):
    Job = apps.get_model("jobs", "Job")
    for job in Job.objects.all().iterator():
        company = getattr(job, "company", None)
        job.company_name = (company.name if company is not None else "") or "Unknown"
        job.source_id = (
            (getattr(job, "external_job_id", None) or "").strip()
            or f"legacy-{job.pk}"
        )
        job.platform = (getattr(job, "source_code", None) or "").strip()
        job.url = (
            (getattr(job, "source_url", None) or "").strip()
            or (getattr(job, "application_url", None) or "").strip()
        )
        job.state = ""
        job.skills = []
        job.e_verified = "yes" if getattr(job, "h1b_available", False) else "unknown"
        job.e_verify_name = ""
        job.days_ago = None
        job.first_seen_at = job.created_at
        job.last_seen_at = job.updated_at
        job.save(
            update_fields=[
                "company_name",
                "source_id",
                "platform",
                "url",
                "state",
                "skills",
                "e_verified",
                "e_verify_name",
                "days_ago",
                "first_seen_at",
                "last_seen_at",
            ]
        )


class Migration(migrations.Migration):

    dependencies = [
        ("jobs", "0001_initial"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="job",
            options={"ordering": ["-posted_at", "-created_at"]},
        ),
        migrations.RemoveIndex(
            model_name="job",
            name="jobs_source__f22227_idx",
        ),
        # Add new CSV fields first (nullable / with safe defaults).
        migrations.AddField(
            model_name="job",
            name="company_name",
            field=models.CharField(blank=True, db_index=True, default="", max_length=255),
        ),
        migrations.AddField(
            model_name="job",
            name="source_id",
            field=models.CharField(
                blank=True,
                db_index=True,
                default="",
                help_text="External job id from the source platform (CSV `id`).",
                max_length=255,
            ),
        ),
        migrations.AddField(
            model_name="job",
            name="skills",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="job",
            name="state",
            field=models.CharField(blank=True, db_index=True, max_length=255),
        ),
        migrations.AddField(
            model_name="job",
            name="platform",
            field=models.CharField(blank=True, db_index=True, max_length=120),
        ),
        migrations.AddField(
            model_name="job",
            name="days_ago",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="job",
            name="url",
            field=models.URLField(blank=True, max_length=1000),
        ),
        migrations.AddField(
            model_name="job",
            name="first_seen_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="job",
            name="last_seen_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="job",
            name="e_verified",
            field=models.CharField(blank=True, default="unknown", max_length=64),
        ),
        migrations.AddField(
            model_name="job",
            name="e_verify_name",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.RunPython(forwards_copy_legacy_job_fields, migrations.RunPython.noop),
        # Tighten constraints after data backfill.
        migrations.AlterField(
            model_name="job",
            name="company_name",
            field=models.CharField(db_index=True, max_length=255),
        ),
        migrations.AlterField(
            model_name="job",
            name="source_id",
            field=models.CharField(
                db_index=True,
                help_text="External job id from the source platform (CSV `id`).",
                max_length=255,
                unique=True,
            ),
        ),
        migrations.AlterField(
            model_name="job",
            name="company",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="jobs",
                to="jobs.company",
            ),
        ),
        migrations.AlterField(
            model_name="job",
            name="location",
            field=models.CharField(blank=True, max_length=512),
        ),
        migrations.AlterField(
            model_name="job",
            name="posted_at",
            field=models.DateTimeField(blank=True, db_index=True, null=True),
        ),
        migrations.AlterField(
            model_name="job",
            name="title",
            field=models.CharField(max_length=512),
        ),
        # Drop legacy columns no longer in the CSV-aligned model.
        migrations.RemoveField(model_name="job", name="application_url"),
        migrations.RemoveField(model_name="job", name="country"),
        migrations.RemoveField(model_name="job", name="currency"),
        migrations.RemoveField(model_name="job", name="experience_level"),
        migrations.RemoveField(model_name="job", name="external_job_id"),
        migrations.RemoveField(model_name="job", name="h1b_available"),
        migrations.RemoveField(model_name="job", name="job_type"),
        migrations.RemoveField(model_name="job", name="max_years"),
        migrations.RemoveField(model_name="job", name="min_years"),
        migrations.RemoveField(model_name="job", name="region"),
        migrations.RemoveField(model_name="job", name="requires_clearance"),
        migrations.RemoveField(model_name="job", name="salary_max"),
        migrations.RemoveField(model_name="job", name="salary_min"),
        migrations.RemoveField(model_name="job", name="source_code"),
        migrations.RemoveField(model_name="job", name="source_url"),
        migrations.RemoveField(model_name="job", name="work_model"),
        migrations.AddIndex(
            model_name="job",
            index=models.Index(fields=["platform", "source_id"], name="jobs_platfor_e05fb8_idx"),
        ),
        migrations.AddIndex(
            model_name="job",
            index=models.Index(fields=["company_name", "title"], name="jobs_company_52314f_idx"),
        ),
    ]
