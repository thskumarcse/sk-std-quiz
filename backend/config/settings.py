import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

ON_RAILWAY = "RAILWAY_ENVIRONMENT_ID" in os.environ

# Local development keeps the previous defaults. On Railway a real key is required.
SECRET_KEY = (
    os.environ["SECRET_KEY"]
    if ON_RAILWAY
    else os.environ.get("SECRET_KEY", "django-insecure-local-development-only")
)

DEBUG = os.environ.get("DEBUG", "false" if ON_RAILWAY else "true").lower() == "true"

ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
PUBLIC_DOMAIN = os.environ.get("RAILWAY_PUBLIC_DOMAIN")
if PUBLIC_DOMAIN:
    ALLOWED_HOSTS += [PUBLIC_DOMAIN, "healthcheck.railway.app"]

FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "accounts",
    "students",
    "subjects",
    "questions",
    "quizzes",
    "attempts",
    "results",
    "interactive",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("SQLITE_PATH", BASE_DIR / "db.sqlite3"),
        "OPTIONS": {
            "timeout": 20,
        },
    }
}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Serves the built React app (index.html, assets, icons) from the site root.
if FRONTEND_DIST.is_dir():
    WHITENOISE_ROOT = FRONTEND_DIST
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

def classroom_origins():
    origins = [
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ]
    try:
        import socket

        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("8.8.8.8", 80))
        address = probe.getsockname()[0]
        probe.close()
        if address and not address.startswith("127."):
            origins.append(f"http://{address}:5173")
    except OSError:
        pass
    return origins


CORS_ALLOWED_ORIGINS = classroom_origins()
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = classroom_origins()
CSRF_COOKIE_HTTPONLY = False
if PUBLIC_DOMAIN:
    CSRF_TRUSTED_ORIGINS.append(f"https://{PUBLIC_DOMAIN}")
if ON_RAILWAY:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "auth": "20/min",
    },
}

ACTIVATION_TOKEN_MINUTES = 15
