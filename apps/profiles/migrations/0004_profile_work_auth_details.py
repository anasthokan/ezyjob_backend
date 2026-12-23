from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("profiles", "0003_job_seeker_registration"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="work_auth_type",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="profile",
            name="work_auth_validity",
            field=models.CharField(blank=True, max_length=64),
        ),
    ]
