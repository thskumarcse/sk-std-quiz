from django.contrib import admin

from quizzes.models import Quiz, QuizClassAssignment, QuizQuestion, QuizStudentAssignment


class QuizQuestionInline(admin.TabularInline):
    model = QuizQuestion
    extra = 0


class QuizClassAssignmentInline(admin.TabularInline):
    model = QuizClassAssignment
    extra = 0


class QuizStudentAssignmentInline(admin.TabularInline):
    model = QuizStudentAssignment
    extra = 0


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "status", "starts_at", "ends_at", "created_by")
    list_filter = ("status", "subject")
    inlines = [QuizQuestionInline, QuizClassAssignmentInline, QuizStudentAssignmentInline]
