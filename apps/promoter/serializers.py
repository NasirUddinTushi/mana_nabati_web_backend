# apps/promoter/serializers.py

from rest_framework import serializers
from apps.events.models import Event


def build_name(user):
    """Safe name builder because custom User model has no get_full_name()."""
    if not user:
        return ""
    first = getattr(user, "first_name", "") or ""
    last = getattr(user, "last_name", "") or ""
    full = (first + " " + last).strip()
    return full if full else user.email


class PromoterEventListSerializer(serializers.ModelSerializer):

    artist_name = serializers.SerializerMethodField()
    agency_name = serializers.SerializerMethodField()
    date_time = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "code",
            "artist_name",
            "agency_name",
            "venue_name",
            "start_datetime",
            "end_datetime",
            "date_time",
            "fee",
            "status",
        ]

    def get_artist_name(self, obj):
        return build_name(obj.artist)

    def get_agency_name(self, obj):
        return build_name(obj.agency)

    def get_date_time(self, obj):
        if obj.start_datetime and obj.end_datetime:
            return {
                "start": obj.start_datetime,
                "end": obj.end_datetime,
            }
        return None
