from django.conf import settings
from django.db import models

from accounts.models import Program, Semester


class Subject(models.Model):
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30, unique=True)
    program = models.ForeignKey(
        Program, on_delete=models.PROTECT, related_name="subjects"
    )
    semester = models.ForeignKey(
        Semester, on_delete=models.PROTECT, related_name="subjects"
    )
    faculty = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subjects_taught",
    )

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} — {self.name}"
