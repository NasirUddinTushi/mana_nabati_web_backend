# account/urls.py
from django.urls import path

from .views import (
    RegisterView,
    VerifyEmailOTPView,
    ResendOTPView,
    LoginView,
    ForgotPasswordView,
    VerifyResetOTPView,
    ResetPasswordView,
    UpdateProfilePhotoView,
    ProfileView,
    ChangePasswordView,
    LogoutView,
    DeleteAccountView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("verify-email/", VerifyEmailOTPView.as_view(), name="verify-email"),
    path("resend-otp/", ResendOTPView.as_view(), name="resend-otp"),

    path("login/", LoginView.as_view(), name="login"),

    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot-password"),
    path("verify-reset-otp/", VerifyResetOTPView.as_view(), name="verify-reset-otp"),
    path("reset-password/", ResetPasswordView.as_view(), name="reset-password"),

    path("profile/upload-photo/", UpdateProfilePhotoView.as_view(), name="upload-photo"),
    path("profile/", ProfileView.as_view(), name="profile"),

    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("logout/", LogoutView.as_view(), name="logout"),

    path("delete-account/", DeleteAccountView.as_view(), name="delete-account"),
]
