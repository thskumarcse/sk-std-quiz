from django.contrib import admin

from subjects.models import Subject


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "program", "semester", "faculty"]
    list_filter = ["program", "semester"]
    search_fields = ["code", "name"]
