from datetime import date

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import Department, FacultyProfile, Program, School, Semester, User
from questions.models import Question
from subjects.models import Subject


class QuestionBankTests(APITestCase):
    def setUp(self):
        school = School.objects.create(name="School of Engineering", code="SOE")
        department = Department.objects.create(
            name="Computer Science and Engineering", code="CSE", school=school
        )
        program = Program.objects.create(
            name="B.Tech CSE",
            code="BTCSE",
            department=department,
            duration_semesters=8,
        )
        program.ensure_semesters()
        semester = Semester.objects.get(program=program, number=3)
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
            date_of_birth=date(1984, 1, 1),
        )
        FacultyProfile.objects.create(
            user=self.other_faculty, emp_id="EMP002", department=department
        )
        self.student = User.objects.create_user(
            username="21CS001",
            password="CampusExam2026",
            full_name="Rahul Verma",
            role=User.Role.STUDENT,
            date_of_birth=date(2004, 8, 12),
        )
        self.subject = Subject.objects.create(
            name="Database Management Systems",
            code="CS301",
            program=program,
            semester=semester,
            faculty=self.faculty,
        )
        self.payload = {
            "subject_id": self.subject.id,
            "question_text": "Which language is used to query a relational database?",
            "difficulty": "easy",
            "marks": 1,
            "correct_label": "B",
            "options": [
                {"label": "A", "option_text": "HTML"},
                {"label": "B", "option_text": "SQL"},
                {"label": "C", "option_text": "CSS"},
                {"label": "D", "option_text": "HTTP"},
            ],
        }

    def test_faculty_can_create_and_list_own_questions(self):
        self.client.force_login(self.faculty)
        created = self.client.post(reverse("question-list"), self.payload, format="json")
        self.assertEqual(created.status_code, 201)
        listed = self.client.get(reverse("question-list"))
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data["questions"]), 1)
        self.assertTrue(
            any(option["is_correct"] for option in listed.data["questions"][0]["options"])
        )

    def test_faculty_cannot_edit_another_faculty_question(self):
        self.client.force_login(self.faculty)
        created = self.client.post(reverse("question-list"), self.payload, format="json")
        question_id = created.data["question"]["id"]
        self.client.force_login(self.other_faculty)
        response = self.client.get(
            reverse("question-detail", kwargs={"question_id": question_id})
        )
        self.assertEqual(response.status_code, 404)

    def test_student_cannot_access_question_bank(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("question-list"))
        self.assertEqual(response.status_code, 403)

    def test_faculty_can_update_question_but_cannot_delete(self):
        self.client.force_login(self.faculty)
        created = self.client.post(reverse("question-list"), self.payload, format="json")
        question_id = created.data["question"]["id"]
        updated_payload = {**self.payload, "question_text": "Updated question text", "marks": 2}
        updated = self.client.put(
            reverse("question-detail", kwargs={"question_id": question_id}),
            updated_payload,
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["question"]["marks"], 2)
        deleted = self.client.delete(
            reverse("question-detail", kwargs={"question_id": question_id})
        )
        self.assertEqual(deleted.status_code, 403)
        self.assertTrue(Question.objects.filter(pk=question_id).exists())

    def test_faculty_can_download_template_and_bulk_upload(self):
        self.client.force_login(self.faculty)
        template = self.client.get(reverse("question-template"))
        self.assertEqual(template.status_code, 200)
        self.assertIn("subject_code", template.content.decode())
        upload = SimpleUploadedFile(
            "questions.csv",
            (
                "subject_code,question_text,option_a,option_b,option_c,option_d,"
                "correct_option,difficulty,marks\n"
                "CS301,Which language queries a database?,HTML,SQL,CSS,HTTP,B,easy,1\n"
            ).encode(),
            content_type="text/csv",
        )
        response = self.client.post(reverse("question-bulk"), {"file": upload})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["created"], 1)
        self.assertEqual(Question.objects.count(), 1)

    def test_admin_can_list_and_delete_subject_questions(self):
        self.client.force_login(self.faculty)
        created = self.client.post(reverse("question-list"), self.payload, format="json")
        question_id = created.data["question"]["id"]
        admin = User.objects.create_user(
            username="skumar",
            password="AdminPass123",
            full_name="S Kumar",
            role=User.Role.ADMIN,
            date_of_birth=date(1990, 1, 1),
        )
        self.client.force_login(admin)
        listed = self.client.get(reverse("admin-question-list"), {"subject": self.subject.id})
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data["questions"]), 1)
        deleted = self.client.delete(
            reverse("admin-question-detail", kwargs={"question_id": question_id})
        )
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Question.objects.filter(pk=question_id).exists())
