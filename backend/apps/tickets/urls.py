from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register("discounts", views.DiscountViewSet, basename="discount")

urlpatterns = [
    path("events/<int:event_id>/ticket-types/", views.EventTicketTypesView.as_view()),
    path("ticket-types/<int:pk>/", views.TicketTypeView.as_view()),
    path("discounts/validate/", views.DiscountValidateView.as_view()),
    path("my-tickets/", views.MyTicketsView.as_view()),
    path("tickets/<int:pk>/", views.TicketDetailView.as_view()),
] + router.urls
