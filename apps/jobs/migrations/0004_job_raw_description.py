from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("jobs", "0003_job_company_charfield"),
    ]

    operations = [
        migrations.AddField(
            model_name="job",
            name="raw_description",
            field=models.TextField(blank=True),
        ),
    ]
