from django.urls import path

from subjects.views import AdminSubjectDetailView, AdminSubjectListView, SubjectListView

urlpatterns = [
    path("", SubjectListView.as_view(), name="subject-list"),
    path("admin/", AdminSubjectListView.as_view(), name="admin-subject-list"),
    path(
        "admin/<int:subject_id>/",
        AdminSubjectDetailView.as_view(),
        name="admin-subject-detail",
    ),
]
