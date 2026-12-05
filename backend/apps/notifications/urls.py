from django.urls import path

from . import views

urlpatterns = [
    path("notifications/", views.ListView.as_view()),
    path("notifications/<int:pk>/read/", views.ReadView.as_view()),
    path("notifications/read-all/", views.ReadAllView.as_view()),
]
