from django.contrib import admin

from students.models import StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ["roll_no", "user", "program", "semester"]
    list_filter = ["program", "semester"]
    search_fields = ["roll_no", "user__full_name"]
