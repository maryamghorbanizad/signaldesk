from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import generics, serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.integrations.email import send_email

from .models import User
from .serializers import LoginSerializer, MeSerializer, RegisterSerializer, check_password_strength

VERIFY_SALT = "verify-email"


def revoke_sessions(user):
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)


def send_verification(user):
    token = signing.dumps(user.pk, salt=VERIFY_SALT)
    send_email(user.email, "تأیید ایمیل SignalDesk",
               f"برای تأیید ایمیل باز کنید:\n{settings.FRONTEND_URL}/#/verify?token={token}")


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def perform_create(self, serializer):
        send_verification(serializer.save())


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    throttle_scope = "auth"


class LogoutView(APIView):
    def post(self, request):
        try:
            token = RefreshToken(request.data.get("refresh", ""))
        except TokenError:
            return Response({"detail": "توکن نامعتبر است."}, status=400)
        if str(token.get("user_id")) != str(request.user.pk):
            return Response({"detail": "توکن متعلق به شما نیست."}, status=403)
        token.blacklist()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = MeSerializer

    def get_object(self):
        return self.request.user


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        try:
            pk = signing.loads(request.data.get("token", ""), salt=VERIFY_SALT, max_age=86400)
        except signing.BadSignature:
            return Response({"detail": "لینک تأیید نامعتبر یا منقضی است."}, status=400)
        User.objects.filter(pk=pk).update(email_verified=True)
        return Response({"detail": "ایمیل تأیید شد."})


class PasswordResetView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        email = str(request.data.get("email", "")).strip()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            send_email(user.email, "بازیابی رمز SignalDesk",
                       f"{settings.FRONTEND_URL}/#/reset?uid={uid}&token={token}")
        # Same answer either way so the endpoint does not reveal who has an account.
        return Response({"detail": "اگر این ایمیل ثبت شده باشد، لینک بازیابی ارسال می‌شود."})


class PasswordConfirmView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        try:
            pk = urlsafe_base64_decode(request.data.get("uid", "")).decode()
            user = User.objects.get(pk=pk)
        except (ValueError, UnicodeDecodeError, User.DoesNotExist):
            user = None
        if not user or not default_token_generator.check_token(user, request.data.get("token", "")):
            return Response({"detail": "لینک بازیابی نامعتبر است."}, status=400)
        password = request.data.get("password", "")
        check_password_strength(password, user)
        user.set_password(password)
        user.save(update_fields=["password"])
        revoke_sessions(user)
        return Response({"detail": "رمز عبور تغییر کرد."})


class PasswordChangeView(APIView):
    throttle_scope = "auth"

    def post(self, request):
        user = request.user
        if not user.check_password(request.data.get("old_password", "")):
            raise serializers.ValidationError({"old_password": ["رمز فعلی اشتباه است."]})
        password = request.data.get("password", "")
        check_password_strength(password, user)
        user.set_password(password)
        user.save(update_fields=["password"])
        revoke_sessions(user)
        return Response({"detail": "رمز تغییر کرد. دوباره وارد شوید."})
