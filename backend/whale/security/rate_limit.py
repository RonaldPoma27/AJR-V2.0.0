from datetime import timedelta
from hashlib import sha256
import hmac
from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone
from whale.models import SecurityRateEvent


def consume(scope: str, subject: str, *, limit: int, window_seconds: int) -> bool:
    """Atomic, PostgreSQL-backed rate gate shared by every application replica."""
    digest = hmac.new(settings.SECRET_KEY.encode(), subject.encode("utf-8", "replace"), sha256).hexdigest()
    now = timezone.now()
    since = now - timedelta(seconds=window_seconds)
    with transaction.atomic():
        if connection.vendor == "postgresql":
            # Serialize check+insert for this exact (scope, subject) pair.
            lock_key = sha256(f"{scope}:{digest}".encode()).hexdigest()[:15]
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock(%s)", [int(lock_key, 16)])
        count = SecurityRateEvent.objects.filter(scope=scope, subject_hash=digest, created_at__gte=since).count()
        if count >= limit:
            return False
        SecurityRateEvent.objects.create(scope=scope, subject_hash=digest, created_at=now)
        return True


def clear(scope: str, subject: str) -> None:
    digest = hmac.new(settings.SECRET_KEY.encode(), subject.encode("utf-8", "replace"), sha256).hexdigest()
    SecurityRateEvent.objects.filter(scope=scope, subject_hash=digest).delete()
