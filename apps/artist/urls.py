from django.urls import path
from .views import (
    ArtistEventListView,
    ArtistEventDetailView,
    ArtistAssistantView
)

urlpatterns = [
    path("events/", ArtistEventListView.as_view()),
    path("events/<uuid:event_id>/", ArtistEventDetailView.as_view()),
    path("assistant/", ArtistAssistantView.as_view()),
]
