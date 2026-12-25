from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Department, FacultyProfile, Program, School, Semester, User
from questions.models import Option, Question
from students.models import StudentProfile
from subjects.models import Subject


class Command(BaseCommand):
    help = "Create demo school, departments, users, and a sample subject."

    @transaction.atomic
    def handle(self, *args, **options):
        school, _ = School.objects.get_or_create(
            code="SOE", defaults={"name": "School of Engineering"}
        )
        cse, _ = Department.objects.get_or_create(
            code="CSE",
            defaults={
                "name": "Computer Science and Engineering",
                "school": school,
            },
        )
        if cse.school_id != school.id or cse.name != "Computer Science and Engineering":
            cse.school = school
            cse.name = "Computer Science and Engineering"
            cse.save()

        it, _ = Department.objects.get_or_create(
            code="IT",
            defaults={"name": "Information Technology", "school": school},
        )
        if it.school_id != school.id:
            it.school = school
            it.save()

        btech_cse, _ = Program.objects.get_or_create(
            code="BTCSE",
            defaults={
                "name": "B.Tech Computer Science and Engineering",
                "department": cse,
                "duration_semesters": 8,
            },
        )
        btech_cse.ensure_semesters()

        btech_it, _ = Program.objects.get_or_create(
            code="BTIT",
            defaults={
                "name": "B.Tech Information Technology",
                "department": it,
                "duration_semesters": 8,
            },
        )
        btech_it.ensure_semesters()

        admin, created = User.objects.get_or_create(
            username="skumar",
            defaults={
                "full_name": "S Kumar",
                "role": User.Role.ADMIN,
                "date_of_birth": date(1990, 1, 1),
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_unusable_password()
            admin.is_activated = False
            admin.save()

        faculty_user, created = User.objects.get_or_create(
            username="EMP001",
            defaults={
                "full_name": "Anita Sharma",
                "role": User.Role.FACULTY,
                "date_of_birth": date(1985, 5, 15),
            },
        )
        if created:
            faculty_user.set_unusable_password()
            faculty_user.is_activated = False
            faculty_user.save()
        FacultyProfile.objects.get_or_create(
            user=faculty_user,
            defaults={"emp_id": "EMP001", "department": cse},
        )

        semester_3, _ = Semester.objects.get_or_create(program=btech_cse, number=3)
        students = [
            ("21CS001", "Rahul Verma", date(2004, 8, 12)),
            ("21CS002", "Priya Nair", date(2004, 11, 3)),
        ]
        for roll_no, full_name, dob in students:
            student_user, created = User.objects.get_or_create(
                username=roll_no,
                defaults={
                    "full_name": full_name,
                    "role": User.Role.STUDENT,
                    "date_of_birth": dob,
                },
            )
            if created:
                student_user.set_unusable_password()
                student_user.is_activated = False
                student_user.save()
            StudentProfile.objects.get_or_create(
                user=student_user,
                defaults={
                    "roll_no": roll_no,
                    "program": btech_cse,
                    "semester": semester_3,
                },
            )

        subject, _ = Subject.objects.get_or_create(
            code="CS301",
            defaults={
                "name": "Database Management Systems",
                "program": btech_cse,
                "semester": semester_3,
                "faculty": faculty_user,
            },
        )
        if not subject.questions.exists():
            sample = Question.objects.create(
                subject=subject,
                created_by=faculty_user,
                question_text="Which language is used to query a relational database?",
                difficulty=Question.Difficulty.EASY,
                marks=1,
            )
            Option.objects.bulk_create(
                [
                    Option(question=sample, label="A", option_text="HTML", is_correct=False),
                    Option(question=sample, label="B", option_text="SQL", is_correct=True),
                    Option(question=sample, label="C", option_text="CSS", is_correct=False),
                    Option(question=sample, label="D", option_text="HTTP", is_correct=False),
                ]
            )

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        self.stdout.write("School: School of Engineering")
        self.stdout.write("Departments: Computer Science and Engineering, Information Technology")
        self.stdout.write("First login uses ID + date of birth, then a new password.")
        self.stdout.write("  Admin    skumar    01-01-1990")
        self.stdout.write("  Faculty  EMP001    15-05-1985")
        self.stdout.write("  Student  21CS001   12-08-2004")
        self.stdout.write("  Student  21CS002   03-11-2004")
