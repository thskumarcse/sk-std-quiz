from django.db import migrations, models
import django.db.models.deletion


def link_student_semesters(apps, schema_editor):
    StudentProfile = apps.get_model("students", "StudentProfile")
    Semester = apps.get_model("accounts", "Semester")
    for profile in StudentProfile.objects.all():
        semester = Semester.objects.get(program_id=profile.program_id, number=profile.semester_number)
        profile.semester = semester
        profile.save(update_fields=["semester"])


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_school_program_semester"),
        ("students", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(
            model_name="studentprofile",
            old_name="programme",
            new_name="program",
        ),
        migrations.RenameField(
            model_name="studentprofile",
            old_name="semester",
            new_name="semester_number",
        ),
        migrations.AddField(
            model_name="studentprofile",
            name="semester",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="students",
                to="accounts.semester",
            ),
        ),
        migrations.RunPython(link_student_semesters, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="studentprofile",
            name="semester_number",
        ),
        migrations.AlterField(
            model_name="studentprofile",
            name="semester",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="students",
                to="accounts.semester",
            ),
        ),
        migrations.AlterField(
            model_name="studentprofile",
            name="program",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="students",
                to="accounts.program",
            ),
        ),
    ]
