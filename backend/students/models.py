from django.conf import settings
from django.db import models

from accounts.models import Program, Semester


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    roll_no = models.CharField(max_length=50, unique=True)
    program = models.ForeignKey(
        Program, on_delete=models.PROTECT, related_name="students"
    )
    semester = models.ForeignKey(
        Semester, on_delete=models.PROTECT, related_name="students"
    )

    class Meta:
        ordering = ["roll_no"]

    def __str__(self):
        return self.roll_no
