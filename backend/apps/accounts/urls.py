from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("auth/register/", views.RegisterView.as_view()),
    path("auth/login/", views.LoginView.as_view()),
    path("auth/logout/", views.LogoutView.as_view()),
    path("auth/token/refresh/", TokenRefreshView.as_view()),
    path("auth/email/verify/", views.VerifyEmailView.as_view()),
    path("auth/password/reset/", views.PasswordResetView.as_view()),
    path("auth/password/confirm/", views.PasswordConfirmView.as_view()),
    path("auth/password/change/", views.PasswordChangeView.as_view()),
    path("auth/me/", views.MeView.as_view()),
]
