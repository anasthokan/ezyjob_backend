from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("autofill", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="customanswer",
            name="keywords",
            field=models.TextField(blank=True),
        ),
    ]
