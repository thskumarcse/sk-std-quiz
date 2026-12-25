from datetime import date, timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import Department, FacultyProfile, Program, School, Semester, User
from attempts.models import Attempt
from questions.models import Option, Question
from quizzes.models import Quiz, QuizClassAssignment, QuizQuestion
from students.models import StudentProfile
from subjects.models import Subject


class StudentQuizAvailabilityTests(APITestCase):
    def setUp(self):
        school = School.objects.create(name="School of Engineering", code="SOE")
        department = Department.objects.create(
            name="Computer Science and Engineering", code="CSE", school=school
        )
        program = Program.objects.create(
            name="MCA",
            code="MCA",
            department=department,
            duration_semesters=4,
        )
        program.ensure_semesters()
        semester = Semester.objects.get(program=program, number=2)
        other_semester = Semester.objects.get(program=program, number=4)
        faculty = User.objects.create_user(
            username="skumar",
            password="CampusExam2026",
            full_name="Prof. (Dr.) Th. Shanta Kumar",
            role=User.Role.ADMIN,
            date_of_birth=date(1970, 1, 1),
        )
        FacultyProfile.objects.create(user=faculty, emp_id="skumar", department=department)
        self.student_user = User.objects.create_user(
            username="20092",
            password="CampusExam2026",
            full_name="Meeshna Thokchom",
            role=User.Role.STUDENT,
            date_of_birth=date(2004, 1, 1),
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            roll_no="20092",
            program=program,
            semester=semester,
        )
        other_user = User.objects.create_user(
            username="20093",
            password="CampusExam2026",
            full_name="Other Student",
            role=User.Role.STUDENT,
            date_of_birth=date(2004, 2, 2),
        )
        self.other_student = StudentProfile.objects.create(
            user=other_user,
            roll_no="20093",
            program=program,
            semester=other_semester,
        )
        subject = Subject.objects.create(
            name="Natural Language Processing",
            code="NLP",
            program=program,
            semester=semester,
            faculty=faculty,
        )
        question = Question.objects.create(
            subject=subject,
            created_by=faculty,
            question_text="Which of the following is an example of NLP?",
            marks=1,
        )
        Option.objects.create(
            question=question, label="A", option_text="Image compression", is_correct=False
        )
        Option.objects.create(
            question=question, label="B", option_text="Speech-to-text conversion", is_correct=True
        )
        Option.objects.create(
            question=question, label="C", option_text="Database indexing", is_correct=False
        )
        Option.objects.create(
            question=question, label="D", option_text="CPU scheduling", is_correct=False
        )
        now = timezone.now()
        self.quiz = Quiz.objects.create(
            title="Quiz 1",
            subject=subject,
            created_by=faculty,
            instructions="test",
            duration_minutes=10,
            starts_at=now - timedelta(minutes=2),
            ends_at=now + timedelta(minutes=8),
            status=Quiz.Status.PUBLISHED,
        )
        QuizQuestion.objects.create(quiz=self.quiz, question=question, order=1, marks=1)
        QuizClassAssignment.objects.create(
            quiz=self.quiz, program=program, semester=semester
        )

    def test_assigned_student_sees_published_class_quiz(self):
        self.client.force_login(self.student_user)
        response = self.client.get("/api/student/quizzes/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["quizzes"]), 1)
        self.assertEqual(response.data["quizzes"][0]["title"], "Quiz 1")
        self.assertEqual(response.data["quizzes"][0]["availability"], "available")

    def test_unassigned_student_does_not_see_quiz(self):
        self.client.force_login(self.other_student.user)
        response = self.client.get("/api/student/quizzes/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["quizzes"], [])

    def test_student_can_start_answer_and_submit(self):
        self.client.force_login(self.student_user)
        started = self.client.post(f"/api/student/quizzes/{self.quiz.id}/start/")
        self.assertEqual(started.status_code, 201)
        attempt_id = started.data["attempt"]["id"]
        question_id = started.data["attempt"]["questions"][0]["id"]
        self.assertNotIn("is_correct", started.data["attempt"]["questions"][0]["options"][0])
        answered = self.client.post(
            f"/api/student/attempts/{attempt_id}/answer/",
            {"question_id": question_id, "selected_label": "B"},
            format="json",
        )
        self.assertEqual(answered.status_code, 200)
        submitted = self.client.post(f"/api/student/attempts/{attempt_id}/submit/")
        self.assertEqual(submitted.status_code, 200)
        attempt = Attempt.objects.get(pk=attempt_id)
        self.assertEqual(attempt.status, Attempt.Status.SUBMITTED)
        self.assertEqual(attempt.score, 1)

        hidden = self.client.get("/api/student/results/")
        self.assertEqual(hidden.status_code, 200)
        self.assertEqual(hidden.data["results"], [])
        blocked = self.client.get(f"/api/student/results/{attempt_id}/")
        self.assertEqual(blocked.status_code, 403)

        self.client.force_login(User.objects.get(username="skumar"))
        published = self.client.post(f"/api/quizzes/{self.quiz.id}/publish-results/")
        self.assertEqual(published.status_code, 200)
        self.assertTrue(published.data["quiz"]["results_published"])

        self.client.force_login(self.student_user)
        visible = self.client.get("/api/student/results/")
        self.assertEqual(visible.status_code, 200)
        self.assertEqual(len(visible.data["results"]), 1)
        self.assertEqual(visible.data["results"][0]["score"], 1)
        self.assertEqual(visible.data["results"][0]["percentage"], 100.0)
        review = self.client.get(f"/api/student/results/{attempt_id}/")
        self.assertEqual(review.status_code, 200)
        self.assertEqual(review.data["result"]["review"][0]["correct_label"], "B")

        self.client.force_login(User.objects.get(username="skumar"))
        creator_results = self.client.get(f"/api/quizzes/{self.quiz.id}/results/")
        self.assertEqual(creator_results.status_code, 200)
        self.assertEqual(len(creator_results.data["results"]), 1)
        self.assertEqual(creator_results.data["results"][0]["roll_no"], "20092")
        self.assertEqual(creator_results.data["results"][0]["score"], 1)
        self.assertEqual(creator_results.data["results"][0]["percentage"], 100.0)

        self.client.force_login(self.student_user)
        blocked_creator_results = self.client.get(f"/api/quizzes/{self.quiz.id}/results/")
        self.assertEqual(blocked_creator_results.status_code, 403)
