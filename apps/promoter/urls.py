from django.urls import path
from .views import (
    PromoterDashboardView,
    PromoterEventListView,
    PromoterEventDetailView,
)

urlpatterns = [

    path("dashboard/", PromoterDashboardView.as_view(), name="promoter-dashboard"),


    path("events/", PromoterEventListView.as_view(), name="promoter-events"),

    
    path("events/<uuid:event_id>/", PromoterEventDetailView.as_view(), name="promoter-event-detail"),
]
