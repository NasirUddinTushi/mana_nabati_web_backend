from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.events.models import Event

User = get_user_model()


USER_FIELD_NAMES = {f.name for f in User._meta.get_fields()}


def _get_user_field_name(candidates):

    for name in candidates:
        if name in USER_FIELD_NAMES:
            return name
    return None


def _set_if_present(instance, candidates, value):

    field_name = _get_user_field_name(candidates)
    if field_name and value is not None:
        setattr(instance, field_name, value)


def _get_attr(instance, candidates, default=""):

    for name in candidates:
        if hasattr(instance, name):
            val = getattr(instance, name)
            if val:
                return val
    return default



# Artist Serializer (User.role == 'artist')

class ArtistSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)

    # User
    full_name = serializers.CharField()
    email = serializers.EmailField()

    # Profile fields
    phone_number = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(required=False, allow_blank=True)
    country = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    state = serializers.CharField(required=False, allow_blank=True)
    postal_code = serializers.CharField(required=False, allow_blank=True)

    upcoming_events_count = serializers.IntegerField(read_only=True)

    # -------------------
    # Representation
    # -------------------
    def to_representation(self, user):
        profile = getattr(user, "profile", None)

        return {
            "id": str(user.id),
            "full_name": user.full_name,
            "email": user.email,

            "phone_number": profile.phone_number if profile else "",
            "city": profile.city if profile else "",
            "country": profile.country if profile else "",
            "address": profile.address if profile else "",
            "state": profile.state if profile else "",
            "postal_code": profile.postal_code if profile else "",

            "upcoming_events_count": Event.objects.filter(artist=user).count(),
        }

    # -------------------
    # CREATE
    # -------------------
    def create(self, validated_data):
        email = validated_data["email"]

        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(
                {"email": "Artist with this email already exists."}
            )

        full_name = validated_data.pop("full_name")
        first_name, *last = full_name.split(" ", 1)

        user = User.objects.create_user(
            email=email,
            role="artist",
            first_name=first_name,
            last_name=last[0] if last else "",
        )
        user.set_unusable_password()
        user.save()

        profile = user.profile
        for field in [
            "phone_number", "city", "country",
            "address", "state", "postal_code"
        ]:
            if field in validated_data:
                setattr(profile, field, validated_data[field])
        profile.save()

        return user

    # -------------------
    # UPDATE
    # -------------------
    def update(self, instance, validated_data):
        if "full_name" in validated_data:
            first, *last = validated_data["full_name"].split(" ", 1)
            instance.first_name = first
            instance.last_name = last[0] if last else ""

        if "email" in validated_data:
            instance.email = validated_data["email"]

        instance.save()

        profile = instance.profile
        for field in [
            "phone_number", "city", "country",
            "address", "state", "postal_code"
        ]:
            if field in validated_data:
                setattr(profile, field, validated_data[field])
        profile.save()

        return instance



# Promoter Serializer (User.role == 'promoter')

class PromoterSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)

    full_name = serializers.CharField()
    email = serializers.EmailField()

    phone_number = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(required=False, allow_blank=True)
    country = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    company_name = serializers.CharField(required=False, allow_blank=True)

    total_events = serializers.IntegerField(read_only=True)

    def to_representation(self, user):
        profile = getattr(user, "profile", None)

        return {
            "id": str(user.id),
            "full_name": user.full_name,
            "email": user.email,
            "phone_number": profile.phone_number if profile else "",
            "company_name": profile.company_name if profile else "",
            "city": profile.city if profile else "",
            "country": profile.country if profile else "",
            "address": profile.address if profile else "",
            "total_events": Event.objects.filter(promoter=user).count(),
        }

    def create(self, validated_data):
        email = validated_data["email"]

        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(
                {"email": "Promoter with this email already exists."}
            )

        full_name = validated_data.pop("full_name")
        first, *last = full_name.split(" ", 1)

        user = User.objects.create_user(
            email=email,
            role="promoter",
            first_name=first,
            last_name=last[0] if last else "",
        )
        user.set_unusable_password()
        user.save()

        profile = user.profile
        for field in [
            "phone_number", "company_name",
            "city", "country", "address"
        ]:
            if field in validated_data:
                setattr(profile, field, validated_data[field])
        profile.save()

        return user

    def update(self, instance, validated_data):
        if "full_name" in validated_data:
            first, *last = validated_data["full_name"].split(" ", 1)
            instance.first_name = first
            instance.last_name = last[0] if last else ""

        if "email" in validated_data:
            instance.email = validated_data["email"]

        instance.save()

        profile = instance.profile
        for field in [
            "phone_number", "company_name",
            "city", "country", "address"
        ]:
            if field in validated_data:
                setattr(profile, field, validated_data[field])
        profile.save()

        return instance