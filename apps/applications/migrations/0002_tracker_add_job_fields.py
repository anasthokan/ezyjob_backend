from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("applications", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="application",
            name="job_type_label",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="application",
            name="resume_used",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="application",
            name="contact_info",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AlterField(
            model_name="application",
            name="compensation",
            field=models.CharField(blank=True, max_length=255),
        ),
    ]
