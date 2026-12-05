from django.urls import path

from . import views

urlpatterns = [
    path("payments/initiate/", views.InitiateView.as_view()),
    path("payments/verify/", views.MockVerifyView.as_view()),
    path("webhooks/payments/", views.WebhookView.as_view()),
]
