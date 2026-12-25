from django.urls import path

from interactive.views import (
    InteractiveAnswerView,
    InteractiveCloseView,
    InteractiveDetailView,
    InteractiveJoinOriginView,
    InteractiveJoinView,
    InteractiveListCreateView,
    InteractiveLiveView,
    InteractiveQrView,
    InteractiveQuestionView,
    InteractiveResultsView,
    InteractiveRevealView,
)

urlpatterns = [
    path("", InteractiveListCreateView.as_view(), name="interactive-list"),
    path("join-origin/", InteractiveJoinOriginView.as_view(), name="interactive-join-origin"),
    path("<int:quiz_id>/", InteractiveDetailView.as_view(), name="interactive-detail"),
    path("<int:quiz_id>/live/", InteractiveLiveView.as_view(), name="interactive-live"),
    path("<int:quiz_id>/close/", InteractiveCloseView.as_view(), name="interactive-close"),
    path("<int:quiz_id>/question/", InteractiveQuestionView.as_view(), name="interactive-question"),
    path("<int:quiz_id>/reveal/", InteractiveRevealView.as_view(), name="interactive-reveal"),
    path("<int:quiz_id>/results/", InteractiveResultsView.as_view(), name="interactive-results"),
    path("<int:quiz_id>/qr/", InteractiveQrView.as_view(), name="interactive-qr"),
    path("join/<str:code>/", InteractiveJoinView.as_view(), name="interactive-join"),
    path("join/<str:code>/answer/", InteractiveAnswerView.as_view(), name="interactive-answer"),
]
