from django.urls import path

from . import views

urlpatterns = [
    path("checkin/events/", views.EventsForStaffView.as_view()),
    path("checkin/scan/", views.ScanView.as_view()),
    path("checkin/manual/", views.ManualView.as_view()),
    path("checkin/event/<int:event_id>/live/", views.LiveView.as_view()),
]
