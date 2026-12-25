from django.db import migrations, models
import django.db.models.deletion


def create_school_and_semesters(apps, schema_editor):
    School = apps.get_model("accounts", "School")
    Department = apps.get_model("accounts", "Department")
    Program = apps.get_model("accounts", "Program")
    Semester = apps.get_model("accounts", "Semester")

    if Department.objects.filter(school__isnull=True).exists():
        school, _ = School.objects.get_or_create(
            code="SOE",
            defaults={"name": "School of Engineering"},
        )
        Department.objects.filter(school__isnull=True).update(school=school)

    for program in Program.objects.all():
        for number in range(1, program.duration_semesters + 1):
            Semester.objects.get_or_create(program=program, number=number)


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
        ("students", "0001_initial"),
        ("subjects", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="School",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150)),
                ("code", models.CharField(max_length=20, unique=True)),
            ],
            options={"ordering": ["code"]},
        ),
        migrations.AddField(
            model_name="department",
            name="school",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="departments",
                to="accounts.school",
            ),
        ),
        migrations.RenameModel(old_name="Programme", new_name="Program"),
        migrations.AlterField(
            model_name="program",
            name="department",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="programs",
                to="accounts.department",
            ),
        ),
        migrations.CreateModel(
            name="Semester",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("number", models.PositiveSmallIntegerField()),
                (
                    "program",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="semesters",
                        to="accounts.program",
                    ),
                ),
            ],
            options={
                "ordering": ["program__code", "number"],
                "unique_together": {("program", "number")},
            },
        ),
        migrations.RunPython(create_school_and_semesters, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="department",
            name="school",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="departments",
                to="accounts.school",
            ),
        ),
    ]
