from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/admin/", include("accounts.admin_urls")),
    path("api/subjects/", include("subjects.urls")),
    path("api/questions/", include("questions.urls")),
    path("api/quizzes/", include("quizzes.urls")),
    path("api/interactive/", include("interactive.urls")),
    path("api/student/", include("attempts.urls")),
]
