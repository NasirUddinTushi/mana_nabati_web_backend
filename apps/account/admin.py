from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import User, Profile, EmailOTP


@admin.register(User)
class UserAdmin(ModelAdmin):
    list_display = ("email", "role", "is_active", "is_staff", "date_joined")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("email", "first_name", "last_name")
    ordering = ("-date_joined",)


@admin.register(Profile)
class ProfileAdmin(ModelAdmin):
    list_display = ("user", "phone_number", "city", "country")
    search_fields = ("user__email", "phone_number", "city")


@admin.register(EmailOTP)
class EmailOTPAdmin(ModelAdmin):
    list_display = ("email", "code", "purpose", "is_used", "created_at")
    list_filter = ("purpose", "is_used")
    search_fields = ("email", "code")
    ordering = ("-created_at",)
