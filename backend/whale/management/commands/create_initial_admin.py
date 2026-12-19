import os
from django.core.management.base import BaseCommand, CommandError
from whale.models import User
from django.core.validators import validate_email
from whale.serializers import validate_new_password

class Command(BaseCommand):
    help = "Crea el administrador inicial de forma idempotente sin restablecer credenciales existentes."
    def handle(self, *args, **options):
        email = (os.getenv("ADMIN_EMAIL") or "").strip().lower()
        password = os.getenv("ADMIN_PASSWORD") or ""
        full_name = (os.getenv("ADMIN_FULL_NAME") or "").strip()
        if not email or not password:
            self.stdout.write(self.style.WARNING("ADMIN_EMAIL/ADMIN_PASSWORD no configurados; se omite el bootstrap."))
            return
        user = User.objects.filter(email__iexact=email).first()
        if user:
            changed = False
            if user.role != "ADMIN": user.role = "ADMIN"; changed = True
            if full_name and not (user.first_name or user.last_name):
                parts = full_name.split(maxsplit=1)
                user.first_name = parts[0]
                user.last_name = parts[1] if len(parts) > 1 else None
                changed = True
            if changed: user.save()
            self.stdout.write(self.style.SUCCESS("Administrador existente verificado; contraseña preservada."))
            return
        try:
            validate_email(email)
            validate_new_password(password)
        except Exception as exc:
            raise CommandError("ADMIN_EMAIL o ADMIN_PASSWORD no cumplen el formato/política requerida") from None
        parts = full_name.split(maxsplit=1)
        User.objects.create_user(email=email, password=password, role="ADMIN",
            first_name=parts[0] if parts else None, last_name=parts[1] if len(parts)>1 else None)
        self.stdout.write(self.style.SUCCESS("Administrador inicial creado."))
