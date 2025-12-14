# account/views.py
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, EmailOTP
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    ProfileSerializer,
    ChangePasswordSerializer,
)
from .utils import generate_otp
from .emails import send_email_otp


def api_response(code: int, success: bool, message: str, data=None, http_status=None):
    if http_status is None:
        http_status = code

    response = {
        "code": code,
        "success": success,
        "message": message,
    }
    if data is not None:
        response["data"] = data

    return Response(response, status=http_status)


def get_tokens_for_user(user: User):
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


# REGISTER 
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)

        if not serializer.is_valid():
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": serializer.errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        user = serializer.save(is_active=False)

        EmailOTP.objects.filter(
            email=user.email,
            purpose=EmailOTP.PURPOSE_VERIFY,
            is_used=False,
        ).delete()

        code = generate_otp()
        otp = EmailOTP.objects.create(
            email=user.email,
            code=code,
            purpose=EmailOTP.PURPOSE_VERIFY,
        )

        send_email_otp(user.email, code, purpose="verify_email")

        return api_response(
            code=201,
            success=True,
            message="Account created. Please verify your email.",
            data={
                "email": user.email,
                "role": user.role,
                "code": code,
                "expires_in": f"{EmailOTP.OTP_LIFETIME_MINUTES} min", 
            },
            http_status=status.HTTP_201_CREATED,
        )


# VERIFY EMAIL OTP 
class VerifyEmailOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        code = request.data.get("code")

        otp = EmailOTP.objects.filter(
            email=email,
            code=code,
            purpose=EmailOTP.PURPOSE_VERIFY,
            is_used=False,
        ).first()

        if not otp:
            return api_response(
                code=400,
                success=False,
                message="Invalid or already used code.",
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        if otp.is_expired:
            otp.is_used = True
            otp.save(update_fields=["is_used"])
            return api_response(
                code=400,
                success=False,
                message="Code has expired. Please request a new one.",
                data={"remaining_seconds": 0},    
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        otp.is_used = True
        otp.save(update_fields=["is_used"])

        user = User.objects.filter(email=email).first()
        if not user:
            return api_response(
                code=404,
                success=False,
                message="User not found.",
                http_status=status.HTTP_404_NOT_FOUND,
            )

        user.is_active = True
        user.save(update_fields=["is_active"])

        return api_response(
            code=200,
            success=True,
            message="Email verification successful.",
            data={"remaining_seconds": otp.remaining_seconds},   
        )


#  RESEND OTP 
class ResendOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")

        user = User.objects.filter(email=email).first()
        if not user:
            return api_response(
                code=404,
                success=False,
                message="User with this email not found.",
                http_status=status.HTTP_404_NOT_FOUND,
            )

        EmailOTP.objects.filter(
            email=email, purpose=EmailOTP.PURPOSE_VERIFY, is_used=False
        ).delete()

        code = generate_otp()
        otp = EmailOTP.objects.create(
            email=email,
            code=code,
            purpose=EmailOTP.PURPOSE_VERIFY,
        )
        send_email_otp(email, code, purpose="verify_email")

        return api_response(
            code=200,
            success=True,
            message="Verification code resent successfully.",
            data={
                "email": email,
                "code": code,
                "expires_in": f"{EmailOTP.OTP_LIFETIME_MINUTES} min",   
            },
        )


#  LOGIN 
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)

        if not serializer.is_valid():
            return api_response(
                code=400,
                success=False,
                message="Validation error.",
                data={"errors": serializer.errors},
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        user = serializer.validated_data["user"]

        if not user.is_active:
            return api_response(
                code=403,
                success=False,
                message="Email not verified yet.",
                http_status=status.HTTP_403_FORBIDDEN,
            )

        tokens = get_tokens_for_user(user)
        profile = getattr(user, "profile", None)

        return api_response(
            code=200,
            success=True,
            message=f"Welcome back, {user.role.capitalize()}!",
            data={
                "user": {
                    "id": str(user.id),
                    "full_name": user.full_name,
                    "email": user.email,
                    "role": user.role,
                    "profile_photo": profile.profile_photo.url
                    if profile and profile.profile_photo
                    else None,
                    "agency_name": profile.agency_name if profile else "",
                },
                "tokens": tokens,
            },
        )


#  FORGOT PASSWORD 
class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")

        user = User.objects.filter(email=email).first()
        if not user:
            return api_response(
                code=404,
                success=False,
                message="User with this email not found.",
                http_status=status.HTTP_404_NOT_FOUND,
            )

        EmailOTP.objects.filter(
            email=email, purpose=EmailOTP.PURPOSE_RESET, is_used=False
        ).delete()

        code = generate_otp()
        otp = EmailOTP.objects.create(
            email=email,
            code=code,
            purpose=EmailOTP.PURPOSE_RESET,
        )
        send_email_otp(email, code, purpose="reset_password")

        return api_response(
            code=200,
            success=True,
            message="Reset code sent to your email.",
            data={
                "email": email,
                "code": code,
                "expires_in": f"{EmailOTP.OTP_LIFETIME_MINUTES} min",   
            },
        )


#  VERIFY RESET OTP 
class VerifyResetOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        code = request.data.get("code")

        otp = EmailOTP.objects.filter(
            email=email,
            code=code,
            purpose=EmailOTP.PURPOSE_RESET,
            is_used=False,
        ).first()

        if not otp:
            return api_response(
                code=400,
                success=False,
                message="Invalid or already used code.",
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        if otp.is_expired:
            otp.is_used = True
            otp.save(update_fields=["is_used"])
            return api_response(
                code=400,
                success=False,
                message="Code expired.",
                data={"remaining_seconds": 0},    
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        otp.is_used = True
        otp.save(update_fields=["is_used"])

        return api_response(
            code=200,
            success=True,
            message="Code verified. Use the reset_token to reset your password.",
            data={
                "reset_token": str(otp.id),
                "remaining_seconds": otp.remaining_seconds,   
            },
        )

# RESET PASSWORD 
class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("reset_token")
        password = request.data.get("enter_password")
        confirm_password = request.data.get("confirm_password")

        otp = EmailOTP.objects.filter(
            id=token,
            purpose=EmailOTP.PURPOSE_RESET,
        ).first()

        if not otp:
            return api_response(
                code=400,
                success=False,
                message="Invalid reset token.",
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(email=otp.email).first()

        if not user:
            return api_response(
                code=404,
                success=False,
                message="User not found.",
                http_status=status.HTTP_404_NOT_FOUND,
            )

        if not password or len(password) < 6:
            return api_response(
                code=400,
                success=False,
                message="Password must be at least 6 characters.",
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        if password != confirm_password:
            return api_response(
                code=400,
                success=False,
                message="Passwords do not match.",
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(password)
        user.save()

        return api_response(
            code=200,
            success=True,
            message="Password updated successfully.",
        )


#  PROFILE PHOTO UPDATE 
class UpdateProfilePhotoView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        photo = request.FILES.get("profile_photo")

        if not photo:
            return api_response(
                code=400,
                success=False,
                message="No image uploaded.",
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        profile = request.user.profile
        profile.profile_photo = photo
        profile.save(update_fields=["profile_photo"])

        return api_response(
            code=200,
            success=True,
            message="Profile photo updated.",
            data={"profile_photo": profile.profile_photo.url},
        )


# PROFILE
class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = request.user.profile
        serializer = ProfileSerializer(profile)
        return api_response(
            code=200,
            success=True,
            message="Profile fetched successfully.",
            data=serializer.data,
        )

    def put(self, request):
        profile = request.user.profile

      
        serializer = ProfileSerializer(
            profile,
            data=request.data,
            partial=True  
        )

        if serializer.is_valid():
            serializer.save()
            return api_response(
                code=200,
                success=True,
                message="Profile updated successfully.",
                data=serializer.data,
            )

        return api_response(
            code=400,
            success=False,
            message="Validation error.",
            data={"errors": serializer.errors},
            http_status=status.HTTP_400_BAD_REQUEST,
        )



#  CHANGE PASSWORD (settings modal) 
class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        if serializer.is_valid():
            serializer.save()
            return api_response(
                code=200,
                success=True,
                message="Password updated successfully.",
            )

        return api_response(
            code=400,
            success=False,
            message="Validation error.",
            data={"errors": serializer.errors},
            http_status=status.HTTP_400_BAD_REQUEST,
        )


# DELETE ACCOUNT (soft delete) 
class DeleteAccountView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        
        # hard delete bypass soft-delete model
        User.objects.filter(id=user.id).delete()

        return api_response(
            code=200,
            success=True,
            message="Your account has been permanently deleted. This action cannot be undone."
        )




class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        
        return api_response(
            code=200,
            success=True,
            message="Logged out successfully."
        )
