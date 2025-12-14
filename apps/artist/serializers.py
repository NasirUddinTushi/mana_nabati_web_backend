from rest_framework import serializers
from apps.events.models import Event, TravelInfo, HotelDinner, Rider, TravelingMember, Guest

class ArtistEventListSerializer(serializers.ModelSerializer):
    venue = serializers.CharField(source="venue_name")
    
    class Meta:
        model = Event
        fields = ["id", "title", "start_datetime", "end_datetime", "venue"]


class TravelInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TravelInfo
        fields = "__all__"


class HotelDinnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = HotelDinner
        fields = "__all__"


class RiderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rider
        fields = "__all__"


class TravelingMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = TravelingMember
        fields = "__all__"


class GuestSerializer(serializers.ModelSerializer):
    class Meta:
        model = Guest
        fields = "__all__"


class ArtistEventDetailSerializer(serializers.ModelSerializer):
    travel_info = TravelInfoSerializer(source="travelinfo", read_only=True)
    hotel_dinner = HotelDinnerSerializer(source="hoteldinner", read_only=True)
    rider = RiderSerializer(read_only=True)
    traveling_party = TravelingMemberSerializer(many=True, source="traveling_members", read_only=True)
    guests = GuestSerializer(many=True, source="guest_list", read_only=True)

    class Meta:
        model = Event
        fields = [
            "id", "title", "description", "start_datetime", "end_datetime",
            "venue_name", "venue_address",
            "travel_info", "hotel_dinner", "rider",
            "traveling_party", "guests"
        ]
