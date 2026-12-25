from django.urls import path

from accounts.views import (
    AdminCreateDepartmentView,
    AdminCreateFacultyView,
    AdminCreateProgramView,
    AdminCreateSchoolView,
    AdminCreateSemesterView,
    AdminCreateStudentView,
    AdminDepartmentDetailView,
    AdminFacultyDetailView,
    AdminLookupView,
    AdminProgramDetailView,
    AdminResetActivationView,
    AdminSchoolDetailView,
    AdminSemesterDetailView,
    AdminStudentDetailView,
    AdminStudentBulkUploadView,
    AdminStudentTemplateView,
    AdminUserDetailView,
    AdminUserListView,
)

urlpatterns = [
    path("lookups/", AdminLookupView.as_view(), name="admin-lookups"),
    path("users/", AdminUserListView.as_view(), name="admin-users"),
    path("schools/", AdminCreateSchoolView.as_view(), name="admin-create-school"),
    path(
        "schools/<int:school_id>/",
        AdminSchoolDetailView.as_view(),
        name="admin-school-detail",
    ),
    path("departments/", AdminCreateDepartmentView.as_view(), name="admin-create-department"),
    path(
        "departments/<int:department_id>/",
        AdminDepartmentDetailView.as_view(),
        name="admin-department-detail",
    ),
    path("programs/", AdminCreateProgramView.as_view(), name="admin-create-program"),
    path(
        "programs/<int:program_id>/",
        AdminProgramDetailView.as_view(),
        name="admin-program-detail",
    ),
    path("semesters/", AdminCreateSemesterView.as_view(), name="admin-create-semester"),
    path(
        "semesters/<int:semester_id>/",
        AdminSemesterDetailView.as_view(),
        name="admin-semester-detail",
    ),
    path("students/", AdminCreateStudentView.as_view(), name="admin-create-student"),
    path(
        "students/template/",
        AdminStudentTemplateView.as_view(),
        name="admin-student-template",
    ),
    path(
        "students/bulk/",
        AdminStudentBulkUploadView.as_view(),
        name="admin-student-bulk",
    ),
    path(
        "students/<int:user_id>/",
        AdminStudentDetailView.as_view(),
        name="admin-student-detail",
    ),
    path("faculty/", AdminCreateFacultyView.as_view(), name="admin-create-faculty"),
    path(
        "faculty/<int:user_id>/",
        AdminFacultyDetailView.as_view(),
        name="admin-faculty-detail",
    ),
    path(
        "users/<int:user_id>/reset-activation/",
        AdminResetActivationView.as_view(),
        name="admin-reset-activation",
    ),
    path(
        "users/<int:user_id>/",
        AdminUserDetailView.as_view(),
        name="admin-user-detail",
    ),
]
