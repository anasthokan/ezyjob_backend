import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("employers", "0003_admin_employer_fields"),
        ("jobs", "0004_job_raw_description"),
        ("lookups", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # These columns already exist on some environments (partial apply / prior schema drift).
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name="job",
                    name="closed_at",
                    field=models.DateTimeField(blank=True, null=True),
                ),
                migrations.AddField(
                    model_name="job",
                    name="country",
                    field=models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="portal_jobs",
                        to="lookups.country",
                    ),
                ),
                migrations.AddField(
                    model_name="job",
                    name="currency",
                    field=models.CharField(blank=True, default="", max_length=3),
                ),
                migrations.AddField(
                    model_name="job",
                    name="department",
                    field=models.CharField(blank=True, max_length=120),
                ),
                migrations.AddField(
                    model_name="job",
                    name="employer_company",
                    field=models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="job_posts",
                        to="employers.companyprofile",
                    ),
                ),
                migrations.AddField(
                    model_name="job",
                    name="employment_type",
                    field=models.CharField(blank=True, max_length=64),
                ),
                migrations.AddField(
                    model_name="job",
                    name="experience_level",
                    field=models.CharField(blank=True, max_length=64),
                ),
                migrations.AddField(
                    model_name="job",
                    name="salary_max",
                    field=models.PositiveIntegerField(blank=True, null=True),
                ),
                migrations.AddField(
                    model_name="job",
                    name="salary_min",
                    field=models.PositiveIntegerField(blank=True, null=True),
                ),
            ],
            database_operations=[],
        ),
        migrations.AddField(
            model_name="job",
            name="h1b_available",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="job",
            name="posted_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="employer_job_posts",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="job",
            name="region",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="portal_jobs",
                to="lookups.region",
            ),
        ),
        migrations.AddField(
            model_name="job",
            name="rejection_reason",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="job",
            name="requires_clearance",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="job",
            name="reviewed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="job",
            name="reviewed_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="reviewed_employer_jobs",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="job",
            name="status",
            field=models.CharField(
                blank=True,
                choices=[
                    ("draft", "Draft"),
                    ("pending_approval", "Pending approval"),
                    ("active", "Active"),
                    ("paused", "Paused"),
                    ("closed", "Closed"),
                    ("expired", "Expired"),
                    ("rejected", "Rejected"),
                ],
                db_index=True,
                default="",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="job",
            name="work_mode",
            field=models.CharField(
                blank=True,
                choices=[
                    ("remote", "Remote"),
                    ("hybrid", "Hybrid"),
                    ("onsite", "Onsite"),
                ],
                default="",
                max_length=16,
            ),
        ),
    ]
