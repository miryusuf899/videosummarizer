from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.core.mail import send_mail
from django.conf import settings
from drf_spectacular.utils import extend_schema
import requests

from .serializers import (
    RegisterSerializer, LoginSerializer, UserSerializer,
    ChangePasswordSerializer, PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer, GoogleAuthSerializer,
)
from utils.response import APIResponse

User = get_user_model()


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Register new user", request=RegisterSerializer, responses={201: UserSerializer})
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        user = serializer.save()
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        verify_url = f"{settings.FRONTEND_URL}/verify-email?uid={uid}&token={token}"
        send_mail("Verify your email", f"Click to verify: {verify_url}", settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)
        return APIResponse.created(UserSerializer(user).data, "Registration successful. Please verify your email.")


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Login with email and password", request=LoginSerializer, responses={200: UserSerializer})
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        user = authenticate(email=serializer.validated_data["email"], password=serializer.validated_data["password"])
        if not user:
            return APIResponse.error("Invalid credentials", status_code=status.HTTP_401_UNAUTHORIZED)
        if not user.is_active:
            return APIResponse.error("Account is disabled", status_code=status.HTTP_403_FORBIDDEN)
        return APIResponse.success({"user": UserSerializer(user).data, "tokens": get_tokens_for_user(user)}, "Login successful")


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Auth"], summary="Logout and blacklist refresh token",
        request={"application/json": {"type": "object", "properties": {"refresh": {"type": "string"}}}})
    def post(self, request):
        try:
            token = RefreshToken(request.data.get("refresh"))
            token.blacklist()
            return APIResponse.success(message="Logged out successfully")
        except TokenError:
            return APIResponse.error("Invalid token")


class MeView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user

    @extend_schema(tags=["Auth"], summary="Get current user profile", responses={200: UserSerializer})
    def get(self, request, *args, **kwargs):
        return APIResponse.success(UserSerializer(request.user).data)

    @extend_schema(tags=["Auth"], summary="Update profile", request=UserSerializer, responses={200: UserSerializer})
    def put(self, request, *args, **kwargs):
        serializer = UserSerializer(request.user, data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        serializer.save()
        return APIResponse.success(serializer.data, "Profile updated")

    @extend_schema(tags=["Auth"], summary="Partially update profile", request=UserSerializer, responses={200: UserSerializer})
    def patch(self, request, *args, **kwargs):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        serializer.save()
        return APIResponse.success(serializer.data, "Profile updated")


class UserStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Auth"], summary="Get user statistics")
    def get(self, request):
        user = request.user
        from apps.summarizer.models import Summary
        from apps.content.models import ContentLink
        from apps.files.models import UploadedFile
        from apps.chat.models import ChatSession
        return APIResponse.success({
            "total_summaries": Summary.objects.filter(user=user).count(),
            "done_summaries": Summary.objects.filter(user=user, status="done").count(),
            "total_content_links": ContentLink.objects.filter(user=user).count(),
            "total_files": UploadedFile.objects.filter(user=user).count(),
            "total_chats": ChatSession.objects.filter(user=user).count(),
        })


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["Auth"], summary="Change password", request=ChangePasswordSerializer)
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        if not request.user.check_password(serializer.validated_data["old_password"]):
            return APIResponse.error("Old password is incorrect")
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save()
        return APIResponse.success(message="Password changed successfully")


class VerifyEmailView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Verify email address",
        request={"application/json": {"type": "object", "properties": {"uid": {"type": "string"}, "token": {"type": "string"}}}})
    def post(self, request):
        uid = request.data.get("uid")
        token = request.data.get("token")
        try:
            pk = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=pk)
        except Exception:
            return APIResponse.error("Invalid verification link")
        if not default_token_generator.check_token(user, token):
            return APIResponse.error("Invalid or expired token")
        user.is_verified = True
        user.save()
        return APIResponse.success(message="Email verified successfully")


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Request password reset link", request=PasswordResetRequestSerializer)
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        try:
            user = User.objects.get(email=serializer.validated_data["email"])
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            reset_url = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
            send_mail("Password Reset", f"Click to reset: {reset_url}", settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)
        except User.DoesNotExist:
            pass
        return APIResponse.success(message="If email exists, reset link has been sent")


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Confirm password reset", request=PasswordResetConfirmSerializer)
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        try:
            pk = force_str(urlsafe_base64_decode(serializer.validated_data["token"]))
            user = User.objects.get(pk=pk)
        except Exception:
            return APIResponse.error("Invalid reset link")
        user.set_password(serializer.validated_data["new_password"])
        user.save()
        return APIResponse.success(message="Password reset successfully")


class GoogleAuthView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(tags=["Auth"], summary="Login or register with Google", request=GoogleAuthSerializer, responses={200: UserSerializer})
    def post(self, request):
        serializer = GoogleAuthSerializer(data=request.data)
        if not serializer.is_valid():
            return APIResponse.error("Validation error", serializer.errors)
        access_token = serializer.validated_data["access_token"]
        try:
            google_response = requests.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=10,
            )
            if google_response.status_code != 200:
                return APIResponse.error("Invalid Google token", status_code=status.HTTP_401_UNAUTHORIZED)
            google_data = google_response.json()
            email = google_data.get("email")
            if not email:
                return APIResponse.error("Email not provided by Google")
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"first_name": google_data.get("given_name", ""), "last_name": google_data.get("family_name", ""), "is_verified": True}
            )
            return APIResponse.success({"user": UserSerializer(user).data, "tokens": get_tokens_for_user(user), "created": created}, "Google auth successful")
        except requests.RequestException:
            return APIResponse.error("Failed to connect to Google")
