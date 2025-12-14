from rest_framework import serializers
from django.contrib.auth import authenticate

from .models import User, Profile


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    full_name = serializers.CharField(write_only=True)
    agency_name = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ["full_name", "email", "password", "role", "agency_name"]

    def validate(self, attrs):
        role = attrs.get("role")

        if role == "agency" and not attrs.get("agency_name"):
            raise serializers.ValidationError(
                {"agency_name": "Agency name is required for agency accounts."}
            )

        return attrs

    def create(self, validated_data):
        full_name = validated_data.pop("full_name")
        agency_name = validated_data.pop("agency_name", "")

        parts = full_name.strip().split(" ", 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ""

        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            role=validated_data["role"],
            first_name=first_name,
            last_name=last_name,
        )

        if user.role == "agency":
            user.profile.agency_name = agency_name
            user.profile.save()

        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        user = authenticate(email=email, password=password)

        if not user:
            raise serializers.ValidationError("Invalid email or password.")

        attrs["user"] = user
        return attrs


class ProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    role = serializers.CharField(source="user.role", read_only=True)
    first_name = serializers.CharField(source="user.first_name")
    last_name = serializers.CharField(source="user.last_name")

    class Meta:
        model = Profile
        fields = [
            "email",
            "role",
            "first_name",
            "last_name",
            "profile_photo",

            "phone_number",
            "date_of_birth",

            "agency_name",
            "company_name",
            "organization_email",
            "organization_phone",
            "total_member",

            "stage_name",
            "artist_type",
            "agent",

            "industry",
            "website",
            "address",
            "city",
            "state",
            "postal_code",
            "country",

            "booking_updates_enabled",
            "payment_received",

            "notify_new_booking",
            "notify_booking_cancel",
            "notify_contract_form_pending",
            "notify_payment_failed",
        ]

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        for attr, value in user_data.items():
            setattr(instance.user, attr, value)
        instance.user.save()

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance



class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=6)
    confirm_new_password = serializers.CharField(write_only=True, min_length=6)

    def validate(self, attrs):
        user = self.context["request"].user

        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({"current_password": "Current password is incorrect."})

        if attrs["new_password"] != attrs["confirm_new_password"]:
            raise serializers.ValidationError({"confirm_new_password": "Passwords do not match."})

        return attrs

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user
