from django.urls import path

from . import views

urlpatterns = [
    path("analytics/overview/", views.OverviewView.as_view()),
    path("analytics/attendees/", views.AttendeesView.as_view()),
    path("analytics/export/", views.ExportView.as_view()),
    path("analytics/admin/", views.AdminOverviewView.as_view()),
]
