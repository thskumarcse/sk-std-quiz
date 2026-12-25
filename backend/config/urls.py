from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404
from django.urls import include, path, re_path


def spa(request):
    """Return the React app for page URLs such as /login or /join/<code>."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.is_file():
        raise Http404("Frontend is not built.")
    return FileResponse(index.open("rb"), content_type="text/html")


urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/admin/", include("accounts.admin_urls")),
    path("api/subjects/", include("subjects.urls")),
    path("api/questions/", include("questions.urls")),
    path("api/quizzes/", include("quizzes.urls")),
    path("api/interactive/", include("interactive.urls")),
    path("api/student/", include("attempts.urls")),
    re_path(r"^(?!api/|django-admin|static/|assets/).*$", spa),
]
