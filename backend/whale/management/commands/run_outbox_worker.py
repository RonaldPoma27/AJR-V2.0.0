import logging
import time
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.db import transaction, OperationalError, ProgrammingError, close_old_connections
from django.db.models import Q
from django.utils import timezone
from whale.models import EmailOutbox, ClientOrder, JobApplication, BackupEmailChallenge, BackupEmailRateEvent, SecurityRateEvent

logger = logging.getLogger("whale.outbox")
BATCH_SIZE = 20


def _send(message):
    from app.core.email import send_email, send_order_regret_email, settings as legacy_settings
    payload = message.payload or {}
    if message.event_type == "order_regret_received":
        send_order_regret_email(to=message.recipient, name=str(payload["name"]),
            order_id=int(payload["order_id"]), request_code=str(payload["request_code"]), strict=True)
        return
    if message.event_type == "order_created":
        rows = [f"Empresa: {payload.get('company_name')}", f"Contacto: {payload.get('contact_name')}",
                f"Email: {payload.get('contact_email')}", f"Teléfono: {payload.get('contact_phone') or ''}",
                f"Rubro: {payload.get('industry')}", f"Problema: {payload.get('problem_description')}"]
        if legacy_settings.notify_email:
            send_email(legacy_settings.notify_email, "Nuevo pedido de proyecto", "\n".join(rows), strict=True)
        send_email(message.recipient, "Recibimos tu solicitud en AJR Data",
            f"Hola {payload.get('contact_name')}, recibimos tu solicitud. La revisaremos pronto.\n\n— AJR Data", strict=True)
        return
    if message.event_type == "order_status_changed":
        send_email(message.recipient, f"Tu pedido #{payload.get('order_id')} tiene una actualización",
            f"Hola {payload.get('contact_name')}, el estado de tu pedido para {payload.get('company_name')} cambió a: {payload.get('status')}.\n\n— AJR Data", strict=True)
        return
    if message.event_type == "application_received":
        if legacy_settings.notify_email:
            send_email(legacy_settings.notify_email, "Nueva postulación",
                f"{payload.get('full_name')} se postuló para {payload.get('area')}. Email: {payload.get('email')}", strict=True)
        send_email(message.recipient, "Recibimos tu postulación en AJR Data",
            f"Hola {payload.get('full_name')}, recibimos tu postulación. Gracias por querer sumarte.\n\n— AJR Data", strict=True)
        return
    raise ValueError("unsupported_event_type")


def _retry_delay(attempts):
    return timedelta(minutes=min(2 ** max(1, min(attempts, 6)), 60))


def deliver_batch():
    now = timezone.now()
    processed = 0
    with transaction.atomic():
        messages = list(EmailOutbox.objects.select_for_update(skip_locked=True)
            .filter(status="PENDING", next_attempt_at__lte=now).order_by("created_at", "id")[:BATCH_SIZE])
        for message in messages:
            try:
                _send(message)
                message.status = "SENT"
                message.sent_at = timezone.now()
                message.last_error = None
            except Exception as exc:
                message.attempts += 1
                message.next_attempt_at = timezone.now() + _retry_delay(message.attempts)
                message.last_error = type(exc).__name__[:120]
                logger.error("Outbox %s falló; intento %s; error=%s", message.pk, message.attempts, type(exc).__name__)
            message.save(update_fields=["status", "sent_at", "attempts", "next_attempt_at", "last_error"])
            processed += 1
    # Same alert policy as Haniel: >24h overdue, repeat no more often than every 6h.
    alert_now = timezone.now()
    with transaction.atomic():
        overdue = EmailOutbox.objects.select_for_update(skip_locked=True).filter(
            status="PENDING", created_at__lte=alert_now-timedelta(hours=24)
        ).filter(Q(last_alerted_at__isnull=True) |
                 Q(last_alerted_at__lte=alert_now-timedelta(hours=6))).order_by("created_at", "id").first()
        if overdue:
            overdue.last_alerted_at = alert_now
            overdue.save(update_fields=["last_alerted_at"])
            logger.error("Outbox pendiente >24h; revisar SMTP. id=%s attempts=%s", overdue.pk, overdue.attempts)
    return processed


def purge_expired():
    now = timezone.now()
    removed_orders, _ = ClientOrder.objects.filter(deleted_at__lt=now-timedelta(days=30)).delete()
    removed_apps, _ = JobApplication.objects.filter(deleted_at__lt=now-timedelta(days=30)).delete()
    retention_hours = 24
    try: retention_hours = max(1, min(720, int(__import__("os").getenv("BACKUP_EMAIL_CHALLENGE_RETENTION_HOURS", "24"))))
    except ValueError: pass
    BackupEmailChallenge.objects.filter(expires_at__lt=now-timedelta(hours=retention_hours)).delete()
    BackupEmailRateEvent.objects.filter(created_at__lt=now-timedelta(hours=retention_hours)).delete()
    SecurityRateEvent.objects.filter(created_at__lt=now-timedelta(days=2)).delete()
    return removed_orders + removed_apps


class Command(BaseCommand):
    help = "Worker único/replicable de outbox y purga; PostgreSQL SKIP LOCKED coordina instancias."
    def add_arguments(self, parser): parser.add_argument("--once", action="store_true")
    def handle(self, *args, **options):
        # Render may start the worker service before the web service finishes its migration.
        while True:
            try:
                EmailOutbox.objects.exists()
                break
            except (OperationalError, ProgrammingError) as exc:
                close_old_connections()
                logger.warning("Esperando el esquema Whale; error=%s", type(exc).__name__)
                time.sleep(5)
        last_purge = 0.0
        while True:
            count = deliver_batch()
            now = time.monotonic()
            if now-last_purge >= 3600:
                try:
                    purged = purge_expired()
                    if purged: logger.info("Papelera: %s registros eliminados definitivamente", purged)
                except Exception as exc:
                    logger.error("Falló la purga; error=%s", type(exc).__name__)
                last_purge = now
            if options["once"]: break
            time.sleep(15 if count else 30)
