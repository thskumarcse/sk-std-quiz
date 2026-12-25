from django.contrib import admin

from attempts.models import Attempt, AttemptAnswer, AttemptQuestion


class AttemptQuestionInline(admin.TabularInline):
    model = AttemptQuestion
    extra = 0


class AttemptAnswerInline(admin.TabularInline):
    model = AttemptAnswer
    extra = 0


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("quiz", "student", "status", "score", "max_score", "started_at", "submitted_at")
    list_filter = ("status", "quiz")
    inlines = [AttemptQuestionInline, AttemptAnswerInline]
