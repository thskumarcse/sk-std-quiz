from django.urls import path

from attempts.views import (
    StudentAttemptAnswerView,
    StudentAttemptDetailView,
    StudentAttemptSubmitView,
    StudentQuizListView,
    StudentQuizStartView,
    StudentResultDetailView,
    StudentResultListView,
)

urlpatterns = [
    path("quizzes/", StudentQuizListView.as_view(), name="student-quiz-list"),
    path("quizzes/<int:quiz_id>/start/", StudentQuizStartView.as_view(), name="student-quiz-start"),
    path("attempts/<int:attempt_id>/", StudentAttemptDetailView.as_view(), name="student-attempt-detail"),
    path(
        "attempts/<int:attempt_id>/answer/",
        StudentAttemptAnswerView.as_view(),
        name="student-attempt-answer",
    ),
    path(
        "attempts/<int:attempt_id>/submit/",
        StudentAttemptSubmitView.as_view(),
        name="student-attempt-submit",
    ),
    path("results/", StudentResultListView.as_view(), name="student-result-list"),
    path(
        "results/<int:attempt_id>/",
        StudentResultDetailView.as_view(),
        name="student-result-detail",
    ),
]
