from django.contrib import admin

from interactive.models import InteractiveOption, InteractiveQuestion, InteractiveQuiz


class InteractiveOptionInline(admin.TabularInline):
    model = InteractiveOption
    extra = 0


class InteractiveQuestionInline(admin.TabularInline):
    model = InteractiveQuestion
    extra = 0
    show_change_link = True


@admin.register(InteractiveQuiz)
class InteractiveQuizAdmin(admin.ModelAdmin):
    list_display = ("title", "join_code", "status", "created_by")
    inlines = [InteractiveQuestionInline]


@admin.register(InteractiveQuestion)
class InteractiveQuestionAdmin(admin.ModelAdmin):
    list_display = ("quiz", "order", "question_text")
    inlines = [InteractiveOptionInline]
