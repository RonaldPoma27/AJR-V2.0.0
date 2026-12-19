"""Verificación de correo alternativo. No ofrece recuperación ni bypass de autenticación."""
from datetime import timedelta
import hashlib, hmac, os, secrets
from django.db import connection, transaction, IntegrityError
from django.core.validators import validate_email
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError, PermissionDenied, Throttled
from whale.models import BackupEmail, BackupEmailChallenge, BackupEmailRateEvent, AuditLog

class ServiceUnavailable(APIException):
    status_code = 503
    default_detail = "backup_service_unavailable"
    default_code = "service_unavailable"

class Conflict(APIException):
    status_code = 409
    default_detail = "backup_conflict"
    default_code = "conflict"


def _config(name, default, minimum=1, maximum=None):
    raw = os.getenv(name)
    try: value = int(raw) if raw not in (None, "") else default
    except ValueError: raise ServiceUnavailable("backup_service_unavailable")
    if value < minimum or (maximum is not None and value > maximum): raise ServiceUnavailable("backup_service_unavailable")
    return value


def _secret():
    value = os.getenv("BACKUP_EMAIL_CODE_SECRET", "")
    if len(value.encode()) < 32:
        raise ServiceUnavailable("backup_service_unavailable")
    return value.encode()


def _digest(value):
    return hmac.new(_secret(), ("ajr-whale-backup-v1:" + value).encode(), hashlib.sha256).hexdigest()


def _code_digest(user_id, email, nonce, code):
    return _digest(f"verify:{user_id}:{email.casefold()}:{nonce}:{code}")


def _lock_key(key):
    if connection.vendor == "postgresql":
        lock = int(hashlib.sha256(key.encode()).hexdigest()[:15], 16)
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [lock])


def _consume_limits(user_id, ip, email=None):
    now = timezone.now()
    user_max = _config("BACKUP_EMAIL_MAX_REQUESTS_USER_PER_HOUR", 5, 1, 10000)
    ip_max = _config("BACKUP_EMAIL_MAX_REQUESTS_IP_PER_HOUR", 20, 1, 100000)
    email_max = _config("BACKUP_EMAIL_MAX_REQUESTS_EMAIL_PER_HOUR", 5, 1, 10000)
    if email is None:
        scopes = [(f"user:{user_id}", 30), (f"ip:{ip}", 120)]
    else:
        scopes = [(f"send-user:{user_id}", user_max), (f"send-ip:{ip}", ip_max),
                  (f"destination:{email.casefold()}", email_max)]
    keyed = sorted((_digest(scope), maximum) for scope, maximum in scopes)
    with transaction.atomic():
        for key, _ in keyed: _lock_key("backup-email:" + key)
        for key, maximum in keyed:
            count = BackupEmailRateEvent.objects.filter(key=key, created_at__gt=now-timedelta(hours=1)).count()
            if count >= maximum:
                raise Throttled(wait=3600, detail="backup_rate_limited")
        BackupEmailRateEvent.objects.bulk_create([BackupEmailRateEvent(key=key, created_at=now) for key, _ in keyed])


def _state(user_id):
    active = BackupEmail.objects.filter(user_id=user_id).first()
    pending = BackupEmailChallenge.objects.filter(user_id=user_id).first()
    ttl = _config("BACKUP_EMAIL_CODE_TTL_MINUTES", 10, 1, 30)
    cooldown = _config("BACKUP_EMAIL_RESEND_COOLDOWN_SECONDS", 60, 1, 3600)
    attempts = _config("BACKUP_EMAIL_MAX_ATTEMPTS", 5, 1, 10)
    return {
        "status": "verified" if active else "pending" if pending else "not_configured",
        "email": active.email if active else None,
        "verified_at": active.verified_at if active else None,
        "pending_email": pending.email if pending else None,
        "expires_at": pending.expires_at if pending else None,
        "resend_available_at": pending.sent_at + timedelta(seconds=cooldown) if pending else None,
        "attempts_remaining": max(0, attempts-pending.attempts) if pending else None,
        "challenge_expired": pending.expires_at <= timezone.now() if pending else False,
        "recovery_available": False,
        "notification_sent": None,
    }


def _reauth(user, password):
    if not isinstance(password, str) or not password or len(password) > 72 or not user.check_password(password):
        raise PermissionDenied("backup_password_incorrect")


def _audit(user, action):
    AuditLog.objects.create(user_id=user.pk, user_email=user.email[:255], user_role=user.role,
                            action=action, entity="backup_emails")


def request_code(user, ip, payload, resend=False):
    if not isinstance(payload, dict): raise ValidationError({"detail": "backup_invalid_input"})
    _consume_limits(user.pk, ip)
    _reauth(user, payload.get("current_password"))
    raw_email = payload.get("email")
    if resend:
        pending_hint = BackupEmailChallenge.objects.filter(user_id=user.pk).first()
        if not pending_hint: raise Conflict("backup_no_challenge")
        raw_email = pending_hint.email
    elif not isinstance(raw_email, str):
        raise ValidationError({"detail": "backup_invalid_input"})
    email = raw_email.strip().lower() if raw_email is not None else None
    if email is not None:
        try: validate_email(email)
        except DjangoValidationError: raise ValidationError({"detail": "backup_invalid_input"}) from None
        if len(email) > 255: raise ValidationError({"detail": "backup_invalid_input"})
    _consume_limits(user.pk, ip, email)
    code = f"{secrets.randbelow(1_000_000):06d}"
    nonce = secrets.token_hex(16)
    ttl = _config("BACKUP_EMAIL_CODE_TTL_MINUTES", 10, 1, 30)
    cooldown = _config("BACKUP_EMAIL_RESEND_COOLDOWN_SECONDS", 60, 1, 3600)
    now = timezone.now()
    # Serialize challenge creation per account. SMTP runs inside this transaction:
    # a transport failure rolls back the pending code instead of leaving an unsent one.
    with transaction.atomic():
        from whale.models import User
        User.objects.select_for_update().get(pk=user.pk)
        pending = BackupEmailChallenge.objects.select_for_update().filter(user_id=user.pk).first()
        if resend and not pending: raise Conflict("backup_no_challenge")
        if resend: email = pending.email
        if not email: raise ValidationError({"detail": "backup_invalid_input"})
        if pending and (now-pending.sent_at).total_seconds() < cooldown:
            raise Throttled(wait=cooldown, detail="backup_cooldown")
        _lock_key("backup-email-address:" + _digest(email.casefold()))
        if BackupEmail.objects.filter(email__iexact=email).exclude(user_id=user.pk).exists():
            raise Conflict("backup_address_unavailable")
        values = {"email": email, "purpose": "backup_email_verify", "nonce": nonce,
                  "code_digest": _code_digest(user.pk, email, nonce, code), "attempts": 0,
                  "sent_at": now, "expires_at": now+timedelta(minutes=ttl)}
        if pending:
            BackupEmailChallenge.objects.filter(user_id=user.pk).update(**values)
        else:
            BackupEmailChallenge.objects.create(user_id=user.pk, **values)
        _audit(user, "backup_code_sent")
        try:
            from app.core.email import send_security_email
            language = payload.get("language") == "en"
            subject = "Verify your backup email" if language else "Verificá tu correo de respaldo"
            body = (f"Your AJR DATA code is {code}. Valid for {ttl} minutes. Never share it." if language
                    else f"Tu código de AJR DATA es {code}. Válido por {ttl} minutos. No lo compartas.")
            send_security_email(email, subject, body)
        except Exception:
            raise ServiceUnavailable("backup_mail_unavailable") from None
    return _state(user.pk)

def verify_code(user, ip, payload):
    if not isinstance(payload, dict) or set(payload.keys()) - {"code", "language"} or not isinstance(payload.get("code"), str):
        raise ValidationError({"detail": "backup_invalid_input"})
    _consume_limits(user.pk, ip)
    invalid_code = False
    exhausted = False
    with transaction.atomic():
        challenge = BackupEmailChallenge.objects.select_for_update().filter(user_id=user.pk).first()
        if not challenge: raise Conflict("backup_no_challenge")
        if challenge.expires_at <= timezone.now(): raise ValidationError({"detail": "backup_code_expired"})
        maximum = _config("BACKUP_EMAIL_MAX_ATTEMPTS",5,1,10)
        if challenge.attempts >= maximum: raise Throttled(wait=3600, detail="backup_attempts_exhausted")
        expected = _code_digest(user.pk, challenge.email, challenge.nonce, str(payload.get("code") or ""))
        if challenge.purpose != "backup_email_verify" or not hmac.compare_digest(challenge.code_digest, expected):
            challenge.attempts += 1
            challenge.save(update_fields=["attempts"])
            _audit(user, "backup_verify_failed")
            invalid_code = True
            exhausted = challenge.attempts >= maximum
        else:
            _lock_key("backup-email-address:" + _digest(challenge.email.casefold()))
            if BackupEmail.objects.filter(email__iexact=challenge.email).exclude(user_id=user.pk).exists():
                raise Conflict("backup_address_unavailable")
            BackupEmail.objects.update_or_create(user_id=user.pk, defaults={"email": challenge.email, "verified_at": timezone.now()})
            challenge.delete()
            _audit(user, "backup_email_verified")
    if invalid_code:
        if exhausted: raise Throttled(wait=3600, detail="backup_attempts_exhausted")
        raise ValidationError({"detail": "backup_code_invalid"})
    result = _state(user.pk)
    result["notification_sent"] = _notify(user.email, payload.get("language"))
    return result


def _notify(email, language):
    try:
        from app.core.email import send_security_email
        is_en = language == "en"
        send_security_email(email,
            "AJR DATA account security" if is_en else "Seguridad de tu cuenta AJR DATA",
            "Your backup email settings changed. If this was not you, contact support." if is_en
            else "Cambió la configuración de tu correo de respaldo. Si no fuiste vos, contactá a soporte.")
        return True
    except Exception:
        return False


def remove_email(user, ip, payload):
    if not isinstance(payload, dict) or set(payload.keys()) - {"current_password", "language"}:
        raise ValidationError({"detail": "backup_invalid_input"})
    _consume_limits(user.pk, ip)
    _reauth(user, payload.get("current_password"))
    with transaction.atomic():
        from whale.models import User
        User.objects.select_for_update().get(pk=user.pk)
        changed = BackupEmail.objects.filter(user_id=user.pk).exists() or BackupEmailChallenge.objects.filter(user_id=user.pk).exists()
        BackupEmail.objects.filter(user_id=user.pk).delete()
        BackupEmailChallenge.objects.filter(user_id=user.pk).delete()
        if changed: _audit(user, "backup_email_removed")
    result = _state(user.pk)
    result["notification_sent"] = _notify(user.email, payload.get("language")) if changed else None
    return result
