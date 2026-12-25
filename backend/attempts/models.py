from django.db import models

from questions.models import Question
from quizzes.models import Quiz
from students.models import StudentProfile


class Attempt(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In progress"
        SUBMITTED = "submitted", "Submitted"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="attempts"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.IN_PROGRESS
    )
    started_at = models.DateTimeField()
    deadline_at = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.PositiveSmallIntegerField(default=0)
    max_score = models.PositiveSmallIntegerField(default=0)

    class Meta:
        unique_together = [("quiz", "student")]
        ordering = ["-started_at", "-id"]

    def __str__(self):
        return f"{self.student.roll_no} · {self.quiz.title}"


class AttemptQuestion(models.Model):
    attempt = models.ForeignKey(
        Attempt, on_delete=models.CASCADE, related_name="attempt_questions"
    )
    question = models.ForeignKey(
        Question, on_delete=models.PROTECT, related_name="attempt_questions"
    )
    order = models.PositiveSmallIntegerField(default=1)
    marks = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["order", "id"]
        unique_together = [("attempt", "question")]


class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(
        Attempt, on_delete=models.CASCADE, related_name="answers"
    )
    question = models.ForeignKey(
        Question, on_delete=models.PROTECT, related_name="attempt_answers"
    )
    selected_label = models.CharField(max_length=1, blank=True)
    is_correct = models.BooleanField(default=False)
    marks_awarded = models.PositiveSmallIntegerField(default=0)

    class Meta:
        unique_together = [("attempt", "question")]
