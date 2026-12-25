from datetime import date, timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import Department, FacultyProfile, Program, School, Semester, User
from questions.models import Option, Question
from quizzes.models import Quiz
from students.models import StudentProfile
from subjects.models import Subject


class QuizCreateTests(APITestCase):
    def setUp(self):
        school = School.objects.create(name="School of Engineering", code="SOE")
        department = Department.objects.create(
            name="Computer Science and Engineering", code="CSE", school=school
        )
        self.program = Program.objects.create(
            name="B.Tech CSE",
            code="BTCSE",
            department=department,
            duration_semesters=8,
        )
        self.program.ensure_semesters()
        self.semester = Semester.objects.get(program=self.program, number=3)
        self.admin = User.objects.create_user(
            username="skumar",
            password="CampusExam2026",
            full_name="Prof. (Dr.) Th. Shanta Kumar",
            role=User.Role.ADMIN,
            date_of_birth=date(1970, 1, 1),
        )
        self.faculty = User.objects.create_user(
            username="EMP001",
            password="CampusExam2026",
            full_name="Anita Sharma",
            role=User.Role.FACULTY,
            date_of_birth=date(1985, 5, 15),
        )
        FacultyProfile.objects.create(
            user=self.faculty, emp_id="EMP001", department=department
        )
        self.other_faculty = User.objects.create_user(
            username="EMP002",
            password="CampusExam2026",
            full_name="Other Faculty",
            role=User.Role.FACULTY,
            date_of_birth=date(1984, 2, 2),
        )
        FacultyProfile.objects.create(
            user=self.other_faculty, emp_id="EMP002", department=department
        )
        student_user = User.objects.create_user(
            username="24BCA001",
            password="CampusExam2026",
            full_name="Riya Das",
            role=User.Role.STUDENT,
            date_of_birth=date(2005, 4, 12),
        )
        self.student = StudentProfile.objects.create(
            user=student_user,
            roll_no="24BCA001",
            program=self.program,
            semester=self.semester,
        )
        self.subject = Subject.objects.create(
            name="Natural Language Processing",
            code="NLP",
            program=self.program,
            semester=self.semester,
            faculty=self.faculty,
        )
        self.question = Question.objects.create(
            subject=self.subject,
            created_by=self.faculty,
            question_text="What does NLP stand for?",
            marks=2,
        )
        Option.objects.create(
            question=self.question, label="A", option_text="Natural Language Processing", is_correct=True
        )
        self.starts_at = timezone.now() + timedelta(hours=1)
        self.ends_at = self.starts_at + timedelta(hours=2)

    def quiz_payload(self, **overrides):
        payload = {
            "title": "NLP Midterm",
            "subject_id": self.subject.id,
            "instructions": "Answer all questions.",
            "duration_minutes": 45,
            "starts_at": self.starts_at.isoformat(),
            "ends_at": self.ends_at.isoformat(),
            "status": "draft",
            "shuffle_questions": True,
            "question_ids": [self.question.id],
            "class_assignments": [
                {"program_id": self.program.id, "semester_id": self.semester.id}
            ],
            "student_ids": [self.student.id],
        }
        payload.update(overrides)
        return payload

    def test_faculty_can_create_quiz(self):
        self.client.force_login(self.faculty)
        response = self.client.post("/api/quizzes/", self.quiz_payload(), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["quiz"]["title"], "NLP Midterm")
        self.assertEqual(response.data["quiz"]["question_count"], 1)
        self.assertEqual(Quiz.objects.count(), 1)

    def test_admin_can_create_quiz(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            "/api/quizzes/",
            self.quiz_payload(status="published"),
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["quiz"]["status"], "published")

    def test_publish_requires_questions_and_assignment(self):
        self.client.force_login(self.faculty)
        response = self.client.post(
            "/api/quizzes/",
            self.quiz_payload(status="published", question_ids=[], class_assignments=[], student_ids=[]),
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_other_faculty_cannot_use_unassigned_subject(self):
        self.client.force_login(self.other_faculty)
        response = self.client.post("/api/quizzes/", self.quiz_payload(), format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Quiz.objects.count(), 0)

    def test_faculty_can_reuse_quiz_for_another_batch(self):
        self.client.force_login(self.faculty)
        created = self.client.post(
            "/api/quizzes/",
            self.quiz_payload(status="published"),
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        quiz_id = created.data["quiz"]["id"]
        reused = self.client.post(f"/api/quizzes/{quiz_id}/reuse/", format="json")
        self.assertEqual(reused.status_code, 201)
        self.assertEqual(reused.data["quiz"]["title"], "NLP Midterm")
        self.assertEqual(reused.data["quiz"]["status"], "draft")
        self.assertEqual(reused.data["quiz"]["question_ids"], [self.question.id])
        self.assertEqual(reused.data["quiz"]["class_assignments"], [])
        self.assertFalse(reused.data["quiz"]["results_published"])
        original = self.client.get(f"/api/quizzes/{quiz_id}/")
        self.assertEqual(original.data["quiz"]["status"], "published")
        self.assertEqual(len(original.data["quiz"]["class_assignments"]), 1)
        self.assertEqual(Quiz.objects.count(), 2)

        self.client.force_login(self.other_faculty)
        blocked = self.client.post(f"/api/quizzes/{quiz_id}/reuse/", format="json")
        self.assertEqual(blocked.status_code, 404)

    def test_semester_report_lists_quiz_batch_and_date(self):
        self.client.force_login(self.faculty)
        created = self.client.post(
            "/api/quizzes/",
            self.quiz_payload(status="published"),
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        local_start = timezone.localtime(self.starts_at)
        period = "jan-jun" if local_start.month <= 6 else "jul-dec"
        other = "jul-dec" if period == "jan-jun" else "jan-jun"
        department_id = self.program.department_id
        report = self.client.get(
            f"/api/quizzes/reports/semester/?year={local_start.year}&period={period}&department_id={department_id}"
        )
        self.assertEqual(report.status_code, 200)
        self.assertEqual(len(report.data["rows"]), 1)
        self.assertEqual(report.data["rows"][0]["quiz_name"], "NLP Midterm")
        self.assertEqual(
            report.data["rows"][0]["batch"],
            f"{self.program.code} Semester {self.semester.number}",
        )
        self.assertEqual(report.data["rows"][0]["date"], local_start.strftime("%d-%m-%Y"))
        empty = self.client.get(
            f"/api/quizzes/reports/semester/?year={local_start.year}&period={other}&department_id={department_id}"
        )
        self.assertEqual(empty.data["rows"], [])
        pdf = self.client.get(
            f"/api/quizzes/reports/semester/pdf/?year={local_start.year}&period={period}&department_id={department_id}"
        )
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_faculty_sees_only_own_quizzes(self):
        self.client.force_login(self.faculty)
        self.client.post("/api/quizzes/", self.quiz_payload(), format="json")
        self.client.force_login(self.other_faculty)
        response = self.client.get("/api/quizzes/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["quizzes"], [])
