import secrets

from django.conf import settings
from django.db import models

JOIN_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_join_code():
    return "".join(secrets.choice(JOIN_ALPHABET) for _ in range(6))


class InteractiveQuiz(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        LIVE = "live", "Live"
        CLOSED = "closed", "Closed"

    title = models.CharField(max_length=200)
    join_code = models.CharField(max_length=6, unique=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="interactive_quizzes",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    current_index = models.PositiveSmallIntegerField(default=0)
    answer_revealed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]

    def __str__(self):
        return self.title


class InteractiveQuestion(models.Model):
    quiz = models.ForeignKey(
        InteractiveQuiz, on_delete=models.CASCADE, related_name="questions"
    )
    order = models.PositiveSmallIntegerField(default=1)
    question_text = models.TextField()
    answer_view = models.TextField(blank=True)
    answer_revealed = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "id"]


def option_label(index):
    label = ""
    number = index + 1
    while number:
        number, remainder = divmod(number - 1, 26)
        label = chr(65 + remainder) + label
    return label


class InteractiveOption(models.Model):
    question = models.ForeignKey(
        InteractiveQuestion, on_delete=models.CASCADE, related_name="options"
    )
    order = models.PositiveSmallIntegerField(default=1)
    label = models.CharField(max_length=8)
    option_text = models.CharField(max_length=300)

    class Meta:
        ordering = ["order", "id"]
        unique_together = [("question", "label")]


class InteractiveResponse(models.Model):
    question = models.ForeignKey(
        InteractiveQuestion, on_delete=models.CASCADE, related_name="responses"
    )
    option = models.ForeignKey(
        InteractiveOption, on_delete=models.CASCADE, related_name="responses"
    )
    participant_key = models.CharField(max_length=64)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("question", "participant_key")]
