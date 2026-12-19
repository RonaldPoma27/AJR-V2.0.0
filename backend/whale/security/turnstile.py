import httpx
from django.conf import settings
from .client_ip import client_ip
from rest_framework.exceptions import APIException, ValidationError

VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"

class ServiceUnavailable(APIException):
    status_code = 503
    default_detail = "La verificación anti-spam no está disponible"
    default_code = "turnstile_unavailable"


def verify_turnstile(token, request):
    secret = settings.TURNSTILE_SECRET_KEY
    if not secret:
        if settings.DEBUG:
            return
        raise ServiceUnavailable("La verificación anti-spam no está disponible")
    if not token or not isinstance(token, str) or len(token) > 4096:
        raise ValidationError({"detail": "Completá la verificación anti-spam"})
    forwarded = client_ip(request)
    data = {"secret": secret, "response": token}
    if forwarded != "unknown": data["remoteip"] = forwarded
    try:
        response = httpx.post(VERIFY_URL, data=data, timeout=8.0)
        response.raise_for_status()
        result = response.json()
    except (httpx.HTTPError, ValueError):
        raise ServiceUnavailable("No se pudo verificar el desafío anti-spam") from None
    if not isinstance(result, dict) or not result.get("success"):
        raise ValidationError({"detail": "La verificación anti-spam no fue válida"})
