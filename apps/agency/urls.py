from django.urls import path
from .views import (
    AgencyDashboardView,
    ArtistListCreateView,
    ArtistDetailView,
    PromoterListCreateView,
    PromoterDetailView,
    AgencyEventListView,
    AgencyEventByDateView,
)

urlpatterns = [
    # Dashboard
    path("dashboard/", AgencyDashboardView.as_view(), name="agency-dashboard"),

    # Artists
    path("artists/", ArtistListCreateView.as_view(), name="agency-artists-list-create"),
    path(
        "artists/<str:artist_id>/",
        ArtistDetailView.as_view(),
        name="agency-artist-detail",
    ),

    # Promoters
    path(
        "promoters/",
        PromoterListCreateView.as_view(),
        name="agency-promoters-list-create",
    ),
    path(
        "promoters/<str:promoter_id>/",
        PromoterDetailView.as_view(),
        name="agency-promoter-detail",
    ),
    path("events/", AgencyEventListView.as_view(), name="agency-event-list"),
    path("events/by-date/", AgencyEventByDateView.as_view(), name="agency-events-by-date"),


]
