import base64
import hashlib
import hmac

from django.conf import settings
from django.db.models import Q
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from custom_auth.models import UserSession
from user.models import User


class TokenService:
    def _sign(self, raw: str) -> str:
        sig = hmac.new(
            settings.JWT_SECRET_KEY.encode(), raw.encode(), hashlib.sha256
        ).digest()
        return f"{raw}.{base64.urlsafe_b64encode(sig).rstrip(b'=').decode()}"

    def _unsign(self, token: str) -> str | None:
        if not token or "." not in token:
            return None
        raw, _, _ = token.rpartition(".")
        if not hmac.compare_digest(token, self._sign(raw)):
            return None
        return raw

    def generate_token_pair(self, user: User) -> dict:
        session = UserSession.create_session(user=user)

        return {
            "access": self._sign(session.access_token),
            "refresh": self._sign(session.refresh_token),
            "access_expires_at": session.access_expires_at.isoformat(),
            "refresh_expires_at": session.refresh_expires_at.isoformat(),
        }

    def verify_access_token(self, token_str: str) -> UserSession | None:
        raw = self._unsign(token_str)
        if raw is None:
            return None

        try:
            session = UserSession.objects.get(access_token=raw)
        except UserSession.DoesNotExist:
            return None

        if session.is_access_expired():
            session.delete()
            return None

        return session

    def refresh_session(self, old_refresh_token: str) -> dict | None:
        raw = self._unsign(old_refresh_token)
        if raw is None:
            return None

        try:
            session = UserSession.objects.get(refresh_token=raw)
        except UserSession.DoesNotExist:
            return None

        if session.is_refresh_expired():
            session.delete()
            return None

        user = session.user
        session.delete()
        return self.generate_token_pair(user)

    def revoke_token(self, raw_token: str, user: User) -> bool:
        deleted_count, _ = (
            UserSession.objects.filter(user=user)
            .filter(Q(access_token=raw_token) | Q(refresh_token=raw_token))
            .delete()
        )
        return deleted_count > 0

    def revoke_all(self, user: User) -> None:
        UserSession.objects.filter(user=user).delete()

    def revoke_others(self, user: User, keep_raw: str) -> None:
        UserSession.objects.filter(user=user).exclude(access_token=keep_raw).delete()


class CustomAuthentication(BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return None

        try:
            parts = auth_header.split()
            if len(parts) != 2 or parts[0].lower() != "bearer":
                return None

            token_str = parts[1]
            token_service = TokenService()
            session = token_service.verify_access_token(token_str)
            if not session or not session.user.is_active:
                raise AuthenticationFailed(
                    "Authentication credentials were not provided."
                )

            return session.user, session.access_token

        except (ValueError, IndexError):
            return None

    def authenticate_header(self, request):
        return 'Bearer realm="api"'


token_service = TokenService()
