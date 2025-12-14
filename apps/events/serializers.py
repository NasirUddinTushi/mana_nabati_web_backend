import uuid
from django.contrib.auth import get_user_model
from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta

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


User = get_user_model()

# --------------------------------------------------------
# EVENT LIST SERIALIZER
# --------------------------------------------------------
class EventListSerializer(serializers.ModelSerializer):
    artists = serializers.SerializerMethodField()
    promoter_name = serializers.SerializerMethodField()
    date_time = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "code",
            "artists",          # ✅ list
            "promoter_name",
            "venue_name",
            "date_time",
            "sales",
            "status",
        ]

    def get_artists(self, obj):
        """
        Collect unique artists from running order slots
        """
        artists_qs = User.objects.filter(
            id__in=obj.stages.values_list(
                "slots__artist_id", flat=True
            )
        ).distinct()

        return [
            {
                "id": str(a.id),
                "name": a.full_name,
                "email": a.email,
            }
            for a in artists_qs
            if a is not None
        ]

    def get_promoter_name(self, obj):
        return obj.promoter.full_name if obj.promoter else ""

    def get_date_time(self, obj):
        if obj.start_datetime:
            start = obj.start_datetime.strftime("%Y-%m-%d %H:%M")
            end = obj.end_datetime.strftime("%Y-%m-%d %H:%M") if obj.end_datetime else ""
            return f"{start} - {end}"
        return ""






# --------------------------------------------------------
# EVENT CREATE SERIALIZER
# --------------------------------------------------------
class EventCreateSerializer(serializers.Serializer):
    title = serializers.CharField()
    promoter_email = serializers.EmailField()
    artist_id = serializers.UUIDField(required=False)
    start_datetime = serializers.DateTimeField(required=False)
    end_datetime = serializers.DateTimeField(required=False)
    venue_name = serializers.CharField(required=False, allow_blank=True)
    sales = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)

    def create(self, validated_data):
        promoter_email = validated_data["promoter_email"]

        try:
            promoter = User.objects.get(email=promoter_email, role="promoter")
        except User.DoesNotExist:
            raise serializers.ValidationError({"promoter_email": "Promoter not found."})

        # artist handle
        artist = None
        if validated_data.get("artist_id"):
            try:
                artist = User.objects.get(id=validated_data["artist_id"], role="artist")
            except User.DoesNotExist:
                raise serializers.ValidationError({"artist_id": "Artist not found."})

        # ---------------------------------------
        # DEFAULT DATE FIX (IMPORTANT PART)
        # ---------------------------------------
        start_datetime = validated_data.get("start_datetime")
        end_datetime = validated_data.get("end_datetime")

        now = timezone.now()

       
        if not start_datetime:
            start_datetime = now

       
        if not end_datetime:
            end_datetime = start_datetime + timedelta(hours=2)

        # ---------------------------------------

        event = Event.objects.create(
            title=validated_data["title"],
            promoter=promoter,
            artist=artist,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            venue_name=validated_data.get("venue_name", ""),
            sales=validated_data.get("sales", 0),
            code=f"BK-{uuid.uuid4().hex[:6].upper()}"
        )

        return event



# --------------------------------------------------------
# EVENT UPDATE SERIALIZER (PUT/PATCH)
# --------------------------------------------------------
class EventUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Event
        fields = [
            "title",
            "code",
            "promoter",
            "artist",
            "agency",
            "venue_name",
            "venue_city",
            "venue_country",
            "start_datetime",
            "end_datetime",
            "fee",
            "sales",
            "status",
        ]
        read_only_fields = ["code"]  # event code normally stays fixed


# --------------------------------------------------------
# EVENT DETAIL SERIALIZER (FULL DATA)
# --------------------------------------------------------
class EventDetailSerializer(serializers.ModelSerializer):

    class Meta:
        model = Event
        fields = "__all__"



# ========================================================
# 1. RUNNING ORDER SERIALIZER
# ========================================================
class RunningOrderSlotSerializer(serializers.ModelSerializer):
    artist_name = serializers.SerializerMethodField()

    class Meta:
        model = RunningOrderSlot
        fields = [
            "id",
            "date",
            "time_from",
            "time_to",
            "artist",
            "artist_name",
        ]

    def get_artist_name(self, obj):
        return obj.artist.first_name if obj.artist else ""


class RunningOrderStageSerializer(serializers.ModelSerializer):
    slots = RunningOrderSlotSerializer(many=True)

    class Meta:
        model = RunningOrderStage
        fields = [
            "id",
            "stage_name",
            "slots",
        ]


# ========================================================
# 2. RIDER SERIALIZER
# ========================================================
class RiderSerializer(serializers.ModelSerializer):

    class Meta:
        model = Rider
        fields = [
            "id",
            "hospitality_notes",
            "tech_notes",
            "hospitality_file",
            "tech_file",
        ]



# ========================================================
# 3. TRAVEL INFO + MEMBERS
# ========================================================
class TravelInfoSerializer(serializers.ModelSerializer):

    class Meta:
        model = TravelInfo
        fields = [
            "travel_in_from",
            "travel_in_to",
            "travel_in_flight_no",
            "travel_in_departure",
            "travel_in_arrival",

            "travel_out_from",
            "travel_out_to",
            "travel_out_flight_no",
            "travel_out_departure",
            "travel_out_arrival",

            "artist_contact_name",
            "artist_contact_phone",
            "artist_contact_email",
        ]


class TravelingMemberSerializer(serializers.ModelSerializer):

    class Meta:
        model = TravelingMember
        fields = [
            "name",
            "phone_number",
            "role",
        ]



# ========================================================
# 4. GUEST LIST SERIALIZER
# ========================================================
class GuestSerializer(serializers.ModelSerializer):

    class Meta:
        model = Guest
        fields = [
            "name",
            "phone_number",
            "role",
            "list_type",
        ]



# ========================================================
# 5. HOTEL & DINNER SERIALIZER
# ========================================================
class HotelDinnerSerializer(serializers.ModelSerializer):

    class Meta:
        model = HotelDinner
        fields = [
            "hotel_buyout",
            "dinner_buyout",

            "hotel_name",
            "hotel_website",
            "hotel_reservation_name",
            "hotel_room_type",
            "hotel_check_in",
            "hotel_check_out",
            "hotel_breakfast_included",
            "hotel_address",

            "dinner_restaurant_name",
            "dinner_date_time",
            "dinner_address",
        ]



# ========================================================
# 6. TRANSPORTATION SERIALIZER
# ========================================================
class TransportLegSerializer(serializers.ModelSerializer):

    class Meta:
        model = TransportLeg
        fields = [
            "leg_type",
            "is_needed",
            "driver_name",
            "driver_number",
            "car_type",
            "license_plate",
            "pickup_location",
            "pickup_time",
            "distance_miles",
        ]



# ========================================================
# 7. VENUE SERIALIZER
# ========================================================
class EventVenueSerializer(serializers.ModelSerializer):

    class Meta:
        model = EventVenue
        fields = [
            "name",
            "website",
            "contact_phone",
            "address",
            "capacity",
            "arrival_info",
            "dressing_room_info",
        ]



# ========================================================
# 8. CONTACTS SERIALIZER
# ========================================================
class EventContactsSerializer(serializers.ModelSerializer):

    class Meta:
        model = EventContacts
        fields = [
            "promoter_name",
            "promoter_phone",
            "promoter_email",

            "technician_name",
            "technician_phone",
            "technician_email",

            "artist_care_name",
            "artist_care_phone",
            "artist_care_email",

            "emergency_contact_name",
            "emergency_contact_phone",
            "emergency_contact_email",
        ]
