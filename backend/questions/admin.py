from django.contrib import admin

from questions.models import Option, Question


class OptionInline(admin.TabularInline):
    model = Option
    extra = 0


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["id", "subject", "difficulty", "marks", "created_by", "updated_at"]
    list_filter = ["difficulty", "subject"]
    search_fields = ["question_text"]
    inlines = [OptionInline]
