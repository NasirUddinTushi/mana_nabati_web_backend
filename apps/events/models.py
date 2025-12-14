import uuid
from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL


# --------------------------------
# Base Model
# --------------------------------
class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True



# --------------------------------
# EVENT MODEL (Event Create Page)
# --------------------------------
class Event(TimeStampedModel):

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("confirmed", "Confirmed"),
        ("cancelled", "Cancelled"),
        ("completed", "Completed"),
    )

    # Event Basic
    title = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True, blank=True)

    # Relation – promoter only required
    promoter = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="promoter_events"
    )

    # OPTIONAL fields (UI te nei - MUST BE NULL/BLANK)
    artist = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="artist_events",
        null=True, blank=True
    )
    agency = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="agency_events",
        null=True, blank=True
    )

    # OPTIONAL – UI te nei
    venue_name = models.CharField(max_length=255, blank=True, default="")
    venue_city = models.CharField(max_length=100, blank=True, default="")
    venue_country = models.CharField(max_length=100, blank=True, default="")

    # OPTIONAL – UI te nei
    start_datetime = models.DateTimeField(null=True, blank=True)
    end_datetime = models.DateTimeField(null=True, blank=True)

    # OPTIONAL financial
    fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    sales = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")

    # Guest allocations
    alloc_aaa = models.PositiveIntegerField(default=0)
    alloc_vip = models.PositiveIntegerField(default=0)
    alloc_ga = models.PositiveIntegerField(default=0)

    # Tab completion flags
    running_order_complete = models.BooleanField(default=False)
    rider_complete = models.BooleanField(default=False)
    travel_complete = models.BooleanField(default=False)
    guest_list_complete = models.BooleanField(default=False)
    hotel_dinner_complete = models.BooleanField(default=False)
    transport_complete = models.BooleanField(default=False)
    venue_complete = models.BooleanField(default=False)
    contacts_complete = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.title} ({self.code})"



# --------------------------------
# 1. Running Order (Many Slots)
# --------------------------------
class RunningOrderStage(TimeStampedModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="stages")
    stage_name = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.stage_name} | {self.event.title}"


class RunningOrderSlot(TimeStampedModel):
    stage = models.ForeignKey(RunningOrderStage, on_delete=models.CASCADE, related_name="slots")
    date = models.DateField()
    time_from = models.TimeField()
    time_to = models.TimeField()

    artist = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.stage.stage_name} | {self.date} | {self.artist}"


# --------------------------------
# 2. Rider Tab
# --------------------------------
class Rider(TimeStampedModel):
    event = models.OneToOneField(Event, on_delete=models.CASCADE, related_name="rider")

    hospitality_notes = models.TextField(blank=True)
    tech_notes = models.TextField(blank=True)

    hospitality_file = models.FileField(upload_to="riders/hospitality/", blank=True, null=True)
    tech_file = models.FileField(upload_to="riders/tech/", blank=True, null=True)

    def __str__(self):
        return f"Rider for {self.event.title}"



# --------------------------------
# 3. Travel Info Tab
# --------------------------------
class TravelInfo(TimeStampedModel):
    event = models.OneToOneField(Event, on_delete=models.CASCADE, related_name="travel_info")

    # Travel In
    travel_in_from = models.CharField(max_length=150, blank=True)
    travel_in_to = models.CharField(max_length=150, blank=True)
    travel_in_flight_no = models.CharField(max_length=50, blank=True)
    travel_in_departure = models.DateTimeField(null=True, blank=True)
    travel_in_arrival = models.DateTimeField(null=True, blank=True)

    # Travel Out
    travel_out_from = models.CharField(max_length=150, blank=True)
    travel_out_to = models.CharField(max_length=150, blank=True)
    travel_out_flight_no = models.CharField(max_length=50, blank=True)
    travel_out_departure = models.DateTimeField(null=True, blank=True)
    travel_out_arrival = models.DateTimeField(null=True, blank=True)

    # Artist Contact (Bottom of UI)
    artist_contact_name = models.CharField(max_length=150, blank=True)
    artist_contact_phone = models.CharField(max_length=30, blank=True)
    artist_contact_email = models.EmailField(blank=True)

    def __str__(self):
        return f"Travel Info | {self.event.title}"



class TravelingMember(TimeStampedModel):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="travel_members")

    name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=30, blank=True)
    role = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.name} ({self.role})"



# --------------------------------
# 4. Guest List Tab
# --------------------------------
class Guest(TimeStampedModel):

    LIST_CHOICES = (
        ("aaa", "AAA"),
        ("vip", "VIP"),
        ("ga", "GA"),
    )

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="guests")
    name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=30, blank=True)
    role = models.CharField(max_length=100, blank=True)   # UI te ase
    list_type = models.CharField(max_length=10, choices=LIST_CHOICES)

    def __str__(self):
        return f"{self.name} ({self.list_type})"



# --------------------------------
# 5. Hotel & Dinner Tab
# --------------------------------
class HotelDinner(TimeStampedModel):
    event = models.OneToOneField(Event, on_delete=models.CASCADE, related_name="hotel_dinner")

    hotel_buyout = models.BooleanField(default=False)
    dinner_buyout = models.BooleanField(default=False)

    # Hotel Info
    hotel_name = models.CharField(max_length=200, blank=True)
    hotel_website = models.URLField(blank=True)
    hotel_reservation_name = models.CharField(max_length=150, blank=True)
    hotel_room_type = models.CharField(max_length=150, blank=True)
    hotel_check_in = models.DateTimeField(null=True, blank=True)
    hotel_check_out = models.DateTimeField(null=True, blank=True)
    hotel_breakfast_included = models.BooleanField(default=False)
    hotel_address = models.CharField(max_length=255, blank=True)

    # Dinner Info
    dinner_restaurant_name = models.CharField(max_length=200, blank=True)
    dinner_date_time = models.DateTimeField(null=True, blank=True)
    dinner_address = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"Hotel & Dinner | {self.event.title}"



# --------------------------------
# 6. Transportation Tab
# --------------------------------
class TransportLeg(TimeStampedModel):

    LEG_CHOICES = (
        ("airport_hotel", "Airport → Hotel"),
        ("hotel_dinner", "Hotel → Dinner"),
        ("dinner_venue", "Dinner → Venue"),
        ("venue_hotel", "Venue → Hotel"),
        ("hotel_airport", "Hotel → Airport"),
    )

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="transport_legs")
    leg_type = models.CharField(max_length=30, choices=LEG_CHOICES)

    is_needed = models.BooleanField(default=True)
    driver_name = models.CharField(max_length=150, blank=True)
    driver_number = models.CharField(max_length=30, blank=True)
    car_type = models.CharField(max_length=100, blank=True)
    license_plate = models.CharField(max_length=50, blank=True)

    pickup_location = models.CharField(max_length=255, blank=True)
    pickup_time = models.DateTimeField(null=True, blank=True)
    distance_miles = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.get_leg_type_display()} | {self.event.title}"



# --------------------------------
# 7. Venue Tab
# --------------------------------
class EventVenue(TimeStampedModel):
    event = models.OneToOneField(Event, on_delete=models.CASCADE, related_name="venue")

    name = models.CharField(max_length=200)
    website = models.URLField(blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    address = models.CharField(max_length=255)
    capacity = models.PositiveIntegerField(default=0)

    arrival_info = models.TextField(blank=True)
    dressing_room_info = models.TextField(blank=True)

    def __str__(self):
        return f"Venue | {self.event.title}"



# --------------------------------
# 8. Contacts Tab
# --------------------------------
class EventContacts(TimeStampedModel):
    event = models.OneToOneField(Event, on_delete=models.CASCADE, related_name="contacts")

    promoter_name = models.CharField(max_length=150)
    promoter_phone = models.CharField(max_length=30)
    promoter_email = models.EmailField()

    technician_name = models.CharField(max_length=150, blank=True)
    technician_phone = models.CharField(max_length=30, blank=True)
    technician_email = models.EmailField(blank=True)

    artist_care_name = models.CharField(max_length=150, blank=True)
    artist_care_phone = models.CharField(max_length=30, blank=True)
    artist_care_email = models.EmailField(blank=True)

    emergency_contact_name = models.CharField(max_length=150, blank=True)
    emergency_contact_phone = models.CharField(max_length=30, blank=True)
    emergency_contact_email = models.EmailField(blank=True)

    def __str__(self):
        return f"Contacts | {self.event.title}"
