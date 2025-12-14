from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from .models import (
    Event,
    RunningOrderStage,
    RunningOrderSlot,
    Rider,
    TravelInfo,
    TravelingMember,
    Guest,
    HotelDinner,
    TransportLeg,
    EventVenue,
    EventContacts,
)


# ================================
# INLINE TABLES (NEW)
# ================================

class RunningOrderSlotInline(TabularInline):
    model = RunningOrderSlot
    extra = 0
    fields = ("date", "time_from", "time_to", "artist")
    ordering = ("date", "time_from")


class RunningOrderStageInline(TabularInline):
    model = RunningOrderStage
    extra = 0
    fields = ("stage_name",)
    show_change_link = True


class TravelingMemberInline(TabularInline):
    model = TravelingMember
    extra = 0
    fields = ("name", "role", "phone_number")


class GuestInline(TabularInline):
    model = Guest
    extra = 0
    fields = ("name", "role", "list_type", "phone_number")
    ordering = ("list_type",)


class TransportLegInline(TabularInline):
    model = TransportLeg
    extra = 0
    fields = (
        "leg_type",
        "is_needed",
        "driver_name",
        "driver_number",
        "car_type",
        "license_plate",
        "pickup_location",
        "pickup_time",
        "distance_miles",
    )


# ================================
# EVENT ADMIN
# ================================

@admin.register(Event)
class EventAdmin(ModelAdmin):
    list_display = ("title", "code", "promoter", "status", "start_datetime", "created_at")
    search_fields = ("title", "code", "promoter__email")
    list_filter = ("status", "venue_city", "venue_country")
    ordering = ("-created_at",)

    inlines = [
        RunningOrderStageInline,
        TravelingMemberInline,
        GuestInline,
        TransportLegInline,
    ]


# ================================
# INDIVIDUAL ADMIN PAGES
# ================================

@admin.register(RunningOrderStage)
class RunningOrderStageAdmin(ModelAdmin):
    list_display = ("event", "stage_name", "created_at")
    search_fields = ("stage_name", "event__title")
    inlines = [RunningOrderSlotInline]


@admin.register(RunningOrderSlot)
class RunningOrderSlotAdmin(ModelAdmin):
    list_display = ("stage", "date", "time_from", "time_to", "artist")
    search_fields = ("artist__first_name", "stage__stage_name")
    list_filter = ("date",)


@admin.register(Rider)
class RiderAdmin(ModelAdmin):
    list_display = ("event", "created_at")
    search_fields = ("event__title",)


@admin.register(TravelInfo)
class TravelInfoAdmin(ModelAdmin):
    list_display = ("event", "travel_in_from", "travel_in_to", "travel_out_from", "travel_out_to")
    search_fields = ("event__title", "travel_in_from", "travel_out_from")


@admin.register(TravelingMember)
class TravelingMemberAdmin(ModelAdmin):
    list_display = ("event", "name", "role", "phone_number")
    search_fields = ("name", "role", "event__title")


@admin.register(Guest)
class GuestAdmin(ModelAdmin):
    list_display = ("event", "name", "role", "list_type", "phone_number")
    list_filter = ("list_type",)
    search_fields = ("name", "event__title")


@admin.register(HotelDinner)
class HotelDinnerAdmin(ModelAdmin):
    list_display = ("event", "hotel_name", "dinner_restaurant_name")
    search_fields = ("hotel_name", "event__title")


@admin.register(TransportLeg)
class TransportLegAdmin(ModelAdmin):
    list_display = ("event", "leg_type", "is_needed", "driver_name", "pickup_location", "pickup_time")
    search_fields = ("driver_name", "event__title")


@admin.register(EventVenue)
class EventVenueAdmin(ModelAdmin):
    list_display = ("event", "name", "capacity", "contact_phone")
    search_fields = ("name", "event__title")


@admin.register(EventContacts)
class EventContactsAdmin(ModelAdmin):
    list_display = ("event", "promoter_name", "promoter_phone", "promoter_email")
    search_fields = ("promoter_name", "promoter_email", "event__title")
