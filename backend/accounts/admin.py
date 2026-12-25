from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.models import (
    ActivationToken,
    Department,
    FacultyProfile,
    Program,
    School,
    Semester,
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["username"]
    list_display = ["username", "full_name", "role", "is_activated", "is_active"]
    list_filter = ["role", "is_activated", "is_active"]
    search_fields = ["username", "full_name"]
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Profile", {"fields": ("full_name", "role", "date_of_birth", "email")}),
        (
            "Status",
            {"fields": ("is_activated", "is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "full_name",
                    "role",
                    "date_of_birth",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
    filter_horizontal = ("groups", "user_permissions")


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ["code", "name"]
    search_fields = ["code", "name"]


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "school"]
    list_filter = ["school"]
    search_fields = ["code", "name"]


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "department", "duration_semesters"]
    list_filter = ["department"]


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ["program", "number"]
    list_filter = ["program"]


@admin.register(FacultyProfile)
class FacultyProfileAdmin(admin.ModelAdmin):
    list_display = ["emp_id", "user", "department"]
    search_fields = ["emp_id", "user__full_name"]


@admin.register(ActivationToken)
class ActivationTokenAdmin(admin.ModelAdmin):
    list_display = ["user", "created_at", "expires_at", "used_at"]
    readonly_fields = ["token", "created_at", "expires_at", "used_at"]
