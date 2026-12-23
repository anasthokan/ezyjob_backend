from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("employers", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="companyprofile",
            name="linkedin_url",
            field=models.URLField(blank=True),
        ),
        migrations.AddField(
            model_name="companyprofile",
            name="accepted_work_authorizations",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="companyprofile",
            name="accepted_terms",
            field=models.BooleanField(default=False),
        ),
    ]
