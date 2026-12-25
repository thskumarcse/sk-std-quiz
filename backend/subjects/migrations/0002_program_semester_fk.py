from django.db import migrations, models
import django.db.models.deletion


def link_subject_semesters(apps, schema_editor):
    Subject = apps.get_model("subjects", "Subject")
    Semester = apps.get_model("accounts", "Semester")
    for subject in Subject.objects.all():
        semester = Semester.objects.get(program_id=subject.program_id, number=subject.semester_number)
        subject.semester = semester
        subject.save(update_fields=["semester"])


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_school_program_semester"),
        ("subjects", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(
            model_name="subject",
            old_name="programme",
            new_name="program",
        ),
        migrations.RenameField(
            model_name="subject",
            old_name="semester",
            new_name="semester_number",
        ),
        migrations.AddField(
            model_name="subject",
            name="semester",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="subjects",
                to="accounts.semester",
            ),
        ),
        migrations.RunPython(link_subject_semesters, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="subject",
            name="semester_number",
        ),
        migrations.AlterField(
            model_name="subject",
            name="semester",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="subjects",
                to="accounts.semester",
            ),
        ),
        migrations.AlterField(
            model_name="subject",
            name="program",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="subjects",
                to="accounts.program",
            ),
        ),
    ]
