from django.conf import settings
from django.db import models

from accounts.models import Program, Semester
from questions.models import Question
from students.models import StudentProfile
from subjects.models import Subject


class Quiz(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CLOSED = "closed", "Closed"

    class StartMode(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        MANUAL = "manual", "Manual"

    title = models.CharField(max_length=200)
    subject = models.ForeignKey(
        Subject, on_delete=models.PROTECT, related_name="quizzes"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quizzes_created",
    )
    instructions = models.TextField(blank=True)
    duration_minutes = models.PositiveSmallIntegerField(default=30)
    start_mode = models.CharField(
        max_length=20, choices=StartMode.choices, default=StartMode.SCHEDULED
    )
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    shuffle_questions = models.BooleanField(default=True)
    results_published = models.BooleanField(default=False)
    results_published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]

    def __str__(self):
        return self.title


class QuizQuestion(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="quiz_questions")
    question = models.ForeignKey(
        Question, on_delete=models.PROTECT, related_name="quiz_questions"
    )
    order = models.PositiveSmallIntegerField(default=1)
    marks = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["order", "id"]
        unique_together = [("quiz", "question")]


class QuizClassAssignment(models.Model):
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="class_assignments"
    )
    program = models.ForeignKey(
        Program, on_delete=models.PROTECT, related_name="quiz_assignments"
    )
    semester = models.ForeignKey(
        Semester, on_delete=models.PROTECT, related_name="quiz_assignments"
    )

    class Meta:
        unique_together = [("quiz", "program", "semester")]


class QuizStudentAssignment(models.Model):
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="student_assignments"
    )
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="quiz_assignments"
    )

    class Meta:
        unique_together = [("quiz", "student")]
