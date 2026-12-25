from django.urls import path

from accounts.views import (
    CsrfView,
    IdentifyView,
    LoginView,
    LogoutView,
    MeView,
    SetPasswordView,
    VerifyDobView,
    BeginActivationView,
    RegisterOptionsView,
    RegisterView,
)

urlpatterns = [
    path("csrf/", CsrfView.as_view(), name="auth-csrf"),
    path("identify/", IdentifyView.as_view(), name="auth-identify"),
    path("register/options/", RegisterOptionsView.as_view(), name="auth-register-options"),
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("verify-dob/", VerifyDobView.as_view(), name="auth-verify-dob"),
    path("begin-activation/", BeginActivationView.as_view(), name="auth-begin-activation"),
    path("set-password/", SetPasswordView.as_view(), name="auth-set-password"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
]
