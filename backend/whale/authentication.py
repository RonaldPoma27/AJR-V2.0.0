from datetime import datetime, timedelta, timezone as dt_timezone
import jwt
from django.conf import settings
from rest_framework import exceptions
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from .models import User

TOKEN_LIFETIME = timedelta(hours=24)  # igual al valor por defecto de Haniel


def issue_access_token(user):
    now = datetime.now(dt_timezone.utc)
    return jwt.encode({"sub": str(user.pk), "iat": now, "exp": now + TOKEN_LIFETIME}, settings.SECRET_KEY, algorithm="HS256")


class LegacyCompatibleJWTAuthentication(BaseAuthentication):
    """Acepta los bearer tokens HS256 emitidos por Haniel y Whale."""
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if parts[0].lower() != b"bearer":
            return None
        if len(parts) != 2:
            raise exceptions.AuthenticationFailed("Credenciales inválidas")
        try:
            payload = jwt.decode(parts[1], settings.SECRET_KEY, algorithms=["HS256"], options={"require": ["sub", "exp"]})
            user = User.objects.get(pk=int(payload["sub"]))
        except (jwt.PyJWTError, ValueError, User.DoesNotExist, TypeError):
            raise exceptions.AuthenticationFailed("Sesión inválida o vencida") from None
        return (user, payload)
