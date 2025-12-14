import uuid
from datetime import timedelta

from django.db import models
from django.utils import timezone
from django.contrib.auth.models import (
    AbstractBaseUser, PermissionsMixin, BaseUserManager
)


#SOFT DELETE MODEL
class SoftDeleteModel(models.Model):
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


# USER MANAGER 
class UserManager(BaseUserManager):

    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address")

        # Normal users MUST have a role
        if not extra_fields.get("is_superuser", False):
            if not extra_fields.get("role"):
                raise ValueError("Role is required for normal users.")

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        # SUPERUSER DOES NOT NEED ROLE
        extra_fields.setdefault("role", None)

        return self.create_user(email, password, **extra_fields)


# ---------- USER MODEL ----------
class User(AbstractBaseUser, PermissionsMixin, SoftDeleteModel):
    ROLE_CHOICES = (
        ("artist", "Artist / Tour Manager"),
        ("promoter", "Promoter / Event Organizer"),
        ("agency", "Artist Agency"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, max_length=255)

    first_name = models.CharField(max_length=50, blank=True)
    last_name = models.CharField(max_length=50, blank=True)

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        null=True,     
        blank=True
    )

    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    REQUIRED_FIELDS = []
    USERNAME_FIELD = "email"

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.email} ({self.role})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


# ---------- PROFILE MODEL ----------
class Profile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.OneToOneField(
        "User",
        on_delete=models.CASCADE,
        related_name="profile"
    )

    
    # PROFILE / PERSONAL
   
    profile_photo = models.ImageField(
        upload_to="profile_photos/",
        blank=True,
        null=True
    )

    phone_number = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)

    
    # ORGANIZATION / AGENCY INFO
   
    agency_name = models.CharField(max_length=150, blank=True)
    company_name = models.CharField(max_length=150, blank=True)

    organization_email = models.EmailField(blank=True)
    organization_phone = models.CharField(max_length=20, blank=True)

    total_member = models.PositiveIntegerField(null=True, blank=True)

    industry = models.CharField(max_length=150, blank=True)
    website = models.URLField(blank=True)

    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=100, blank=True)

    
    # BOOKING / ARTIST RELATED 
   
    stage_name = models.CharField(max_length=100, blank=True)
    artist_type = models.CharField(max_length=100, blank=True)
    agent = models.CharField(max_length=150, blank=True)

    booking_updates_enabled = models.BooleanField(default=False)
    payment_received = models.BooleanField(default=False)

   
    # NOTIFICATION SETTINGS (FIX BUG BASE)
   
    notify_new_booking = models.BooleanField(default=True)
    notify_booking_cancel = models.BooleanField(default=True)
    notify_contract_form_pending = models.BooleanField(default=True)
    notify_payment_failed = models.BooleanField(default=True)

   
    # META
   
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.user.email}"




# ---------- EMAIL OTP ----------
class EmailOTP(models.Model):
    PURPOSE_VERIFY = "verify_email"
    PURPOSE_RESET = "reset_password"

    PURPOSE_CHOICES = (
        (PURPOSE_VERIFY, "Verify Email"),
        (PURPOSE_RESET, "Reset Password"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField()
    code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=30, choices=PURPOSE_CHOICES)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    # OTP expiry time: 5 minutes
    OTP_LIFETIME_MINUTES = 5

    class Meta:
        indexes = [
            models.Index(fields=["email", "purpose"]),
        ]

    @property
    def is_expired(self):
        
        return timezone.now() > self.created_at + timedelta(minutes=self.OTP_LIFETIME_MINUTES)

    @property
    def remaining_seconds(self):
        
        expiry_time = self.created_at + timedelta(minutes=self.OTP_LIFETIME_MINUTES)
        remaining = (expiry_time - timezone.now()).total_seconds()
        return max(int(remaining), 0)

    def __str__(self):
        return f"{self.email} - {self.purpose} - {self.code}"
