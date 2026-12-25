from django.urls import path

from quizzes.views import (
    QuizDetailView,
    QuizListCreateView,
    QuizOptionsView,
    QuizCloseView,
    QuizPublishResultsView,
    QuizReportView,
    QuizResultsView,
    QuizReuseView,
    QuizStartView,
    SemesterReportView,
)

urlpatterns = [
    path("options/", QuizOptionsView.as_view(), name="quiz-options"),
    path("reports/semester/", SemesterReportView.as_view(), name="semester-report"),
    path(
        "reports/semester/<str:file_format>/",
        SemesterReportView.as_view(),
        name="semester-report-file",
    ),
    path("", QuizListCreateView.as_view(), name="quiz-list"),
    path("<int:quiz_id>/", QuizDetailView.as_view(), name="quiz-detail"),
    path(
        "<int:quiz_id>/publish-results/",
        QuizPublishResultsView.as_view(),
        name="quiz-publish-results",
    ),
    path(
        "<int:quiz_id>/results/",
        QuizResultsView.as_view(),
        name="quiz-results",
    ),
    path(
        "<int:quiz_id>/reports/<str:report_name>/<str:file_format>/",
        QuizReportView.as_view(),
        name="quiz-report",
    ),
    path("<int:quiz_id>/reuse/", QuizReuseView.as_view(), name="quiz-reuse"),
    path("<int:quiz_id>/start/", QuizStartView.as_view(), name="quiz-start"),
    path("<int:quiz_id>/close/", QuizCloseView.as_view(), name="quiz-close"),
]
