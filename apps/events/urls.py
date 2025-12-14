from django.urls import path
from .views import (
    EventListCreateView,
    EventDetailView,
    RunningOrderView,
    RunningOrderDeleteView,  
    RiderView,
    TravelInfoView,
    GuestListView,
    HotelDinnerView,
    TransportationView,
    VenueView,
    ContactsView,
    EventStatusUpdateView,
)

urlpatterns = [
    path("", EventListCreateView.as_view(), name="events-list-create"),
    path("<uuid:event_id>/", EventDetailView.as_view(), name="events-detail"),

    path("<uuid:event_id>/running-order/", RunningOrderView.as_view(), name="event-running-order"),

    
    path("<uuid:event_id>/running-order/delete/", RunningOrderDeleteView.as_view(),
         name="event-running-order-delete"),

    path("<uuid:event_id>/rider/", RiderView.as_view(), name="event-rider"),
    path("<uuid:event_id>/travel/", TravelInfoView.as_view(), name="event-travel"),
    path("<uuid:event_id>/guests/", GuestListView.as_view(), name="event-guests"),
    path("<uuid:event_id>/hotel-dinner/", HotelDinnerView.as_view(), name="event-hotel-dinner"),
    path("<uuid:event_id>/transportation/", TransportationView.as_view(), name="event-transportation"),
    path("<uuid:event_id>/venue/", VenueView.as_view(), name="event-venue"),
    path("<uuid:event_id>/contacts/", ContactsView.as_view(), name="event-contacts"),
    path("<uuid:event_id>/status/", EventStatusUpdateView.as_view(), name="event-status-update"),

]
