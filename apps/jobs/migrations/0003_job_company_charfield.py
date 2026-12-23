import django.db.models.deletion
from django.db import migrations, models


class RenameFieldIfPresent(migrations.RenameField):
    """Rename a column only when the old name still exists.

    This database was already migrated by older jobs migrations that were
    later replaced (``0003_rename_company_name_to_company`` and the removed
    ``0004``). Those left ``company`` and ``company_ref_id`` in place, so a
    second rename of ``company_id`` fails with MySQL 1054.
    """

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        from_model = from_state.apps.get_model(app_label, self.model_name)
        to_model = to_state.apps.get_model(app_label, self.model_name)
        old_column = from_model._meta.get_field(self.old_name).column
        new_column = to_model._meta.get_field(self.new_name).column
        with schema_editor.connection.cursor() as cursor:
            columns = {
                column.name
                for column in schema_editor.connection.introspection.get_table_description(
                    cursor, from_model._meta.db_table
                )
            }
        if old_column not in columns:
            if new_column in columns:
                return
        super().database_forwards(app_label, schema_editor, from_state, to_state)


class Migration(migrations.Migration):
    """Match Job.company (CSV string) and Job.company_ref (optional Company link)."""

    dependencies = [
        ("jobs", "0002_align_job_fields_with_csv"),
    ]

    operations = [
        RenameFieldIfPresent(
            model_name="job",
            old_name="company",
            new_name="company_ref",
        ),
        # Drop this index before renaming company_name. SQLite rebuilds the
        # table on AlterField and would still look up the old field name.
        migrations.RemoveIndex(
            model_name="job",
            name="jobs_company_52314f_idx",
        ),
        RenameFieldIfPresent(
            model_name="job",
            old_name="company_name",
            new_name="company",
        ),
        migrations.AlterField(
            model_name="job",
            name="company",
            field=models.CharField(blank=True, db_index=True, max_length=255, null=True),
        ),
        migrations.AlterField(
            model_name="job",
            name="company_ref",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="jobs",
                to="jobs.company",
            ),
        ),
        migrations.AddIndex(
            model_name="job",
            index=models.Index(fields=["company", "title"], name="jobs_company_52314f_idx"),
        ),
    ]
