from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("profiles", "0002_profile_github_url_profile_personal_website_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="preferred_name",
            field=models.CharField(blank=True, max_length=150),
        ),
        migrations.AddField(
            model_name="profile",
            name="pronouns",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="profile",
            name="phone_country_code",
            field=models.CharField(blank=True, default="+1", max_length=8),
        ),
        migrations.AddField(
            model_name="profile",
            name="address_line1",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="profile",
            name="address_line2",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="profile",
            name="state",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="profile",
            name="postal_code",
            field=models.CharField(blank=True, max_length=32),
        ),
        migrations.AddField(
            model_name="profile",
            name="country_name",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="profile",
            name="work_authorized",
            field=models.CharField(blank=True, max_length=8),
        ),
        migrations.AddField(
            model_name="profile",
            name="needs_sponsorship_answer",
            field=models.CharField(blank=True, max_length=8),
        ),
        migrations.AddField(
            model_name="profile",
            name="willing_to_relocate",
            field=models.CharField(blank=True, max_length=8),
        ),
        migrations.AddField(
            model_name="profile",
            name="remote_ok",
            field=models.CharField(blank=True, max_length=8),
        ),
        migrations.AddField(
            model_name="profile",
            name="over_18",
            field=models.CharField(blank=True, max_length=8),
        ),
        migrations.AddField(
            model_name="profile",
            name="desired_salary",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="profile",
            name="notice_period",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="profile",
            name="how_heard",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="profile",
            name="gender",
            field=models.CharField(blank=True, max_length=32),
        ),
        migrations.AddField(
            model_name="profile",
            name="race_ethnicity",
            field=models.CharField(blank=True, max_length=80),
        ),
        migrations.AddField(
            model_name="profile",
            name="veteran_status",
            field=models.CharField(blank=True, max_length=32),
        ),
        migrations.AddField(
            model_name="profile",
            name="disability_status",
            field=models.CharField(blank=True, max_length=32),
        ),
        migrations.AddField(
            model_name="profile",
            name="cover_letter",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="profile",
            name="accepted_terms",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="profile",
            name="registration_completed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="experience",
            name="start_label",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="experience",
            name="end_label",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="education",
            name="graduation_year",
            field=models.CharField(blank=True, max_length=16),
        ),
    ]
