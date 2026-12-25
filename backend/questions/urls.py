from django.urls import path

from questions.views import (
    AdminQuestionDetailView,
    AdminQuestionListView,
    QuestionBulkUploadView,
    QuestionDetailView,
    QuestionListCreateView,
    QuestionTemplateView,
)

urlpatterns = [
    path("", QuestionListCreateView.as_view(), name="question-list"),
    path("template/", QuestionTemplateView.as_view(), name="question-template"),
    path("bulk/", QuestionBulkUploadView.as_view(), name="question-bulk"),
    path("admin/", AdminQuestionListView.as_view(), name="admin-question-list"),
    path(
        "admin/<int:question_id>/",
        AdminQuestionDetailView.as_view(),
        name="admin-question-detail",
    ),
    path("<int:question_id>/", QuestionDetailView.as_view(), name="question-detail"),
]
