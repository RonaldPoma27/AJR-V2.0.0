from datetime import timedelta, datetime, time, date, timezone as dt_timezone
from django.db import connection
from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, ValidationError
from rest_framework.views import APIView
from django.http import FileResponse, Http404
from pathlib import Path
from zoneinfo import ZoneInfo
from .authentication import issue_access_token
from .models import (User, Service, PortfolioItem, PortfolioMedia, BlogPost, Partner, ClientOrder,
                     JobApplication, Ticket, TicketComment, TicketUpdate, SupportTicket, SupportMessage,
                     AgileProject, IpBlock, AuditLog, SecurityRateEvent, EmailOutbox)
from .permissions import IsStaffRole, IsAdminRole, PublicReadStaffWrite, PublicReadAdminWrite
from .serializers import (UserReadSerializer, RegisterSerializer, ProfileSerializer,
                          ServiceSerializer, PortfolioSerializer, BlogSerializer,
                          PartnerSerializer, ClientOrderSerializer, ClientOrderStatusSerializer,
                          ApplicationSerializer, ApplicationCreateSerializer,
                          TicketSerializer, TicketDetailSerializer, TicketCommentSerializer,
                          SupportTicketSerializer, SupportTicketDetailSerializer, AgileProjectSerializer)
from .security.turnstile import verify_turnstile
from .security.client_ip import client_ip
from .security.rate_limit import consume, clear
from django.db import transaction
from django.db.models import Count
from rest_framework import serializers
from django.contrib.auth.hashers import make_password, check_password

DUMMY_LOGIN_HASH = make_password("not-a-real-password")


def _client_ip(request):
    return client_ip(request)


def _audit_staff(request, action, entity, entity_id=None, label=None, fields=None):
    user = getattr(request, "user", None)
    if not user or not getattr(user, "is_authenticated", False) or user.role not in {"ADMIN", "TECHNICIAN"}:
        return
    changes = {name: {"changed": True} for name in sorted(fields)} if fields else None
    AuditLog.objects.create(user_id=user.pk, user_email=user.email[:255], user_role=user.role,
        action=action, entity=entity, entity_id=str(entity_id) if entity_id is not None else None,
        entity_label=(str(label)[:255] if label else None), changes=changes,
        ip=_client_ip(request), method=request.method, path=request.path)


def _status_counts(model):
    choices = model._meta.get_field("status").choices
    counts = {value: 0 for value, _ in choices}
    qs = model.objects.all()
    if any(field.name == "deleted_at" for field in model._meta.fields):
        qs = qs.filter(deleted_at__isnull=True)
    for row in qs.values("status").annotate(total=Count("id")):
        counts[row["status"]] = row["total"]
    return counts


def _page_args(request, default_limit=20):
    try:
        skip = int(request.query_params.get("skip", 0))
        limit = int(request.query_params.get("limit", default_limit))
    except (TypeError, ValueError):
        raise ValidationError({"detail": "skip y limit deben ser números enteros"})
    if skip < 0 or limit < 1 or limit > 100:
        raise ValidationError({"detail": "skip debe ser >= 0 y limit debe estar entre 1 y 100"})
    return skip, limit


def _status_filter(model, value):
    if value and value not in {choice for choice, _label in model._meta.get_field("status").choices}:
        raise ValidationError({"status": "Estado inválido"})
    return value


@api_view(["GET"])
@permission_classes([AllowAny])
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return Response({"status": "ok", "version": "ajrdata-4.0-whale"})


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    ip = _client_ip(request)
    active_block = IpBlock.objects.filter(ip=ip, kind="login_lock", released_at__isnull=True, blocked_until__gt=timezone.now()).first()
    if active_block:
        return Response({"detail": "Demasiados intentos fallidos. Tu IP está bloqueada."}, status=429,
                        headers={"Retry-After": str(max(1, int((active_block.blocked_until-timezone.now()).total_seconds())))})
    if not consume("register", ip, limit=5, window_seconds=3600):
        return Response({"detail": "Demasiados intentos. Probá más tarde."}, status=429)
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    verify_turnstile(serializer.validated_data.get("turnstile_token"), request)
    if User.objects.filter(email__iexact=serializer.validated_data["email"]).exists():
        return Response({"detail": "El email ya está registrado"}, status=409)
    try:
        user = serializer.save()
    except Exception:
        # IntegrityError race on unique email; do not leak DB internals.
        if User.objects.filter(email__iexact=serializer.validated_data["email"]).exists():
            return Response({"detail": "El email ya está registrado"}, status=409)
        raise
    payload = UserReadSerializer(user).data
    payload.update({"access_token": issue_access_token(user), "token_type": "bearer"})
    return Response(payload, status=201)


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    ip = _client_ip(request)
    active_block = IpBlock.objects.filter(ip=ip, kind="login_lock", released_at__isnull=True, blocked_until__gt=timezone.now()).first()
    if active_block:
        return Response({"detail": "Demasiados intentos. Intentá nuevamente más tarde."}, status=429,
                        headers={"Retry-After": str(max(1, int((active_block.blocked_until-timezone.now()).total_seconds()))), "X-Block-Kind": "login_lock"})
    # Existing frontend sends OAuth2 form-urlencoded: username=email, password=...
    raw_email = request.data.get("username") or request.data.get("email") or ""
    password = request.data.get("password") or ""
    if not isinstance(raw_email, str) or not isinstance(password, str):
        raise ValidationError({"detail": "Credenciales inválidas"})
    email = raw_email.strip().lower()
    if not email or len(email) > 255 or len(password.encode("utf-8")) > 72:
        raise ValidationError({"detail": "Credenciales inválidas"})
    verify_turnstile(request.data.get("turnstile_token"), request)
    user = User.objects.filter(email__iexact=email).first()
    valid = bool(user and password and user.check_password(password))
    if user is None or not password:
        check_password(password, DUMMY_LOGIN_HASH)
    if not valid:
        if user and user.role in {"ADMIN", "TECHNICIAN"}:
            AuditLog.objects.create(user_id=user.pk, user_email=user.email, user_role=user.role,
                action="login_failed", ip=ip, method="POST", path="/api/auth/login")
        if not consume("login_failure", ip, limit=4, window_seconds=600):
            now = timezone.now(); until = now + timedelta(minutes=10)
            active = IpBlock.objects.filter(ip=ip, kind="login_lock", released_at__isnull=True).order_by("-blocked_until").first()
            if active: IpBlock.objects.filter(pk=active.pk).update(blocked_until=until, reason="login_failures")
            else: IpBlock.objects.create(ip=ip, kind="login_lock", reason="login_failures", blocked_until=until)
            AuditLog.objects.create(action="ip_locked", entity="ip", entity_id=ip, entity_label=ip,
                ip=ip, method="POST", path="/api/auth/login", detail="5 failed login attempts")
            return Response({"detail": "Demasiados intentos. Intentá nuevamente más tarde."}, status=429,
                            headers={"Retry-After": "600", "X-Block-Kind": "login_lock"})
        return Response({"detail": "Email o contraseña incorrectos"}, status=401, headers={"WWW-Authenticate": "Bearer"})
    clear("login_failure", ip)
    if user.role in {"ADMIN", "TECHNICIAN"}:
        AuditLog.objects.create(user_id=user.pk, user_email=user.email, user_role=user.role,
            action="login", ip=ip, method="POST", path="/api/auth/login")
    return Response({"access_token": issue_access_token(user), "token_type": "bearer"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    return Response(UserReadSerializer(request.user).data)


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def update_me(request):
    if set(request.data.keys()) != {"first_name", "last_name"}: raise ValidationError({"detail": "Campos inválidos"})
    serializer = ProfileSerializer(request.user, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(UserReadSerializer(request.user).data)


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def change_password(request):
    if set(request.data.keys()) != {"current_password", "new_password"}:
        raise ValidationError({"detail": "Campos inválidos"})
    current = request.data.get("current_password")
    new = request.data.get("new_password")
    if not isinstance(current, str) or not isinstance(new, str):
        raise ValidationError({"detail": "Campos inválidos"})
    if not current or len(current) > 72:
        raise ValidationError({"current_password": "La contraseña actual es inválida"})
    if new == current:
        raise ValidationError({"new_password": "La contraseña nueva tiene que ser distinta de la actual"})
    if not request.user.check_password(current):
        raise ValidationError({"current_password": "La contraseña actual no es correcta"})
    from .serializers import validate_new_password
    validate_new_password(new)
    request.user.set_password(new)
    request.user.save(update_fields=["password"])
    return Response(status=204)

@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def change_email(request):
    if set(request.data.keys()) != {"current_email", "new_email", "current_password"}:
        raise ValidationError({"detail": "Campos inválidos"})
    current_email = request.data.get("current_email")
    new_email = request.data.get("new_email")
    password = request.data.get("current_password")
    if not all(isinstance(value, str) for value in (current_email, new_email, password)):
        raise ValidationError({"detail": "Campos inválidos"})
    current_email = current_email.strip().lower()
    new_email = new_email.strip().lower()
    if not new_email or len(password) > 72 or current_email != request.user.email.lower() or new_email == current_email or not request.user.check_password(password):
        raise ValidationError({"detail": "No se pudo verificar la cuenta"})
    from django.core.validators import validate_email
    from django.core.exceptions import ValidationError as DjangoValidationError
    try: validate_email(new_email)
    except DjangoValidationError: raise ValidationError({"new_email": "Ingresá un email válido"}) from None
    if len(new_email) > 255: raise ValidationError({"new_email": "El email es demasiado largo"})
    if User.objects.exclude(pk=request.user.pk).filter(email__iexact=new_email).exists():
        return Response({"detail": "El email ya está registrado"}, status=409)
    request.user.email = new_email
    request.user.save(update_fields=["email"])
    return Response(UserReadSerializer(request.user).data)


class AuditedModelViewSet(viewsets.ModelViewSet):
    def perform_create(self, serializer):
        with transaction.atomic():
            obj = serializer.save()
            _audit_staff(self.request, "create", obj._meta.db_table, obj.pk, getattr(obj, "title", None) or getattr(obj, "name", None))
    def perform_update(self, serializer):
        fields = list(serializer.validated_data.keys())
        with transaction.atomic():
            obj = serializer.save()
            _audit_staff(self.request, "update", obj._meta.db_table, obj.pk, getattr(obj, "title", None) or getattr(obj, "name", None), fields)
    def perform_destroy(self, instance):
        with transaction.atomic():
            _audit_staff(self.request, "delete", instance._meta.db_table, instance.pk, getattr(instance, "title", None) or getattr(instance, "name", None))
            instance.delete()

class StaffWriteViewSet(AuditedModelViewSet):
    permission_classes = [PublicReadStaffWrite]

class ServiceViewSet(AuditedModelViewSet):
    queryset = Service.objects.all().order_by("id")
    serializer_class = ServiceSerializer
    permission_classes = [PublicReadAdminWrite]
class PortfolioViewSet(StaffWriteViewSet):
    queryset = PortfolioItem.objects.all().order_by("position", "-created_at", "-id")
    serializer_class = PortfolioSerializer
    def destroy(self, request, *args, **kwargs):
        if request.user.role != "ADMIN": raise PermissionDenied()
        return super().destroy(request, *args, **kwargs)
    @action(detail=False, methods=["post"], permission_classes=[IsStaffRole], url_path="reorder")
    def reorder(self, request):
        if set(request.data.keys()) != {"ids"}: raise ValidationError({"detail": "Campos inválidos"})
        ids = request.data.get("ids")
        if not isinstance(ids, list) or not 1 <= len(ids) <= 100 or any(type(x) is not int for x in ids): raise ValidationError({"ids": "Lista de identificadores inválida"})
        if len(set(ids)) != len(ids): raise ValidationError({"ids": "La lista de prioridad contiene proyectos repetidos"})
        with transaction.atomic():
            items = list(PortfolioItem.objects.select_for_update().all())
            if set(ids) != {x.pk for x in items} or len(ids) != len(items): return Response({"detail": "La lista de proyectos cambió. Actualizá y volvé a ordenar."}, status=409)
            for position, item_id in enumerate(ids): PortfolioItem.objects.filter(pk=item_id).update(position=position)
            ordered = PortfolioItem.objects.filter(pk__in=ids).order_by("position", "-created_at", "-id")
            _audit_staff(request, "reorder", "portfolio_items", None, "Portfolio", ["position"])
        return Response(PortfolioSerializer(ordered, many=True).data)
class BlogPostViewSet(AuditedModelViewSet):
    queryset = BlogPost.objects.all().order_by("-created_at", "-id")
    serializer_class = BlogSerializer
    permission_classes = [PublicReadAdminWrite]
class PartnerViewSet(AuditedModelViewSet):
    queryset = Partner.objects.all().order_by("id")
    serializer_class = PartnerSerializer
    permission_classes = [PublicReadAdminWrite]

def _regret_receipt(order, request, expected_email=None):
    import secrets
    with transaction.atomic():
        order = ClientOrder.objects.select_for_update().get(pk=order.pk)
        if order.deleted_at is not None or (expected_email is not None and order.contact_email.casefold() != expected_email):
            raise Http404
        if order.regret_requested_at and order.regret_code:
            return {"code": order.regret_code, "request_code": order.regret_code, "order_id": order.pk,
                    "requested_at": order.regret_requested_at, "already_requested": True}
        now = timezone.now()
        code = "AJR-AR-" + secrets.token_hex(8).upper()
        order.regret_requested_at = now; order.regret_code = code
        order.save(update_fields=["regret_requested_at", "regret_code"])
        AuditLog.objects.create(user_id=order.user_id, user_email=order.contact_email[:255],
            user_role="USER" if order.user_id else None, action="regret_requested", entity="client_orders",
            entity_id=str(order.pk), entity_label=f"Pedido #{order.pk} · {order.company_name}",
            ip=_client_ip(request), method="POST", path=request.path,
            detail="Solicitud de arrepentimiento recibida.")
        EmailOutbox.objects.create(dedupe_key=f"order-regret:{order.pk}", event_type="order_regret_received",
            order_id=order.pk, recipient=order.contact_email,
            payload={"name": order.contact_name, "order_id": order.pk, "request_code": code})
    return {"code": code, "request_code": code, "order_id": order.pk,
            "requested_at": now, "already_requested": False}


class ClientOrderViewSet(AuditedModelViewSet):
    serializer_class = ClientOrderSerializer
    permission_classes = [IsAuthenticated]
    def get_serializer_class(self):
        if self.action in {"update", "partial_update"}: return ClientOrderStatusSerializer
        return ClientOrderSerializer
    def get_permissions(self):
        if self.action == "list": return [IsStaffRole()]
        if self.action == "destroy": return [IsAdminRole()]
        if self.action in {"regret", "arrepentimiento_publico"}: return [AllowAny()]
        return [IsAuthenticated()]
    def get_queryset(self):
        qs = ClientOrder.objects.filter(deleted_at__isnull=True).order_by("-created_at", "-id")
        return qs if self.request.user.role in {"ADMIN", "TECHNICIAN"} else qs.filter(user_id=self.request.user.pk)
    def list(self, request, *args, **kwargs):
        qs = ClientOrder.objects.filter(deleted_at__isnull=True).order_by("-created_at", "-id")
        status_filter = _status_filter(ClientOrder, request.query_params.get("status"))
        filtered = qs.filter(status=status_filter) if status_filter else qs
        total = filtered.count(); skip, limit = _page_args(request)
        return Response({"total": total, "items": ClientOrderSerializer(filtered[skip:skip+limit], many=True).data, "counts": _status_counts(ClientOrder)})
    def create(self, request, *args, **kwargs):
        if not consume("orders", _client_ip(request), limit=5, window_seconds=3600):
            return Response({"detail": "Demasiados envíos. Probá más tarde."}, status=429)
        if request.data.get("website"):
            return Response({"ok": True}, status=201)
        verify_turnstile(request.data.get("turnstile_token"), request)
        payload = {k:v for k,v in request.data.items() if k not in {"turnstile_token", "website", "status", "regret_requested_at", "regret_code", "user_id"}}
        serializer = self.get_serializer(data=payload)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            order = serializer.save(user=request.user)
            _audit_staff(request, "create", "client_orders", order.pk, f"Pedido #{order.pk} · {order.company_name}")
            EmailOutbox.objects.create(
                dedupe_key=f"order-created:{order.pk}", event_type="order_created", order_id=order.pk,
                recipient=order.contact_email,
                payload={"order_id": order.pk, "company_name": order.company_name, "contact_name": order.contact_name,
                         "contact_email": order.contact_email, "contact_phone": order.contact_phone,
                         "industry": order.industry, "problem_description": order.problem_description})
        return Response({"ok": True}, status=201)
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    def perform_update(self, serializer):
        previous = serializer.instance.status
        with transaction.atomic():
            order = serializer.save()
            if order.status != previous:
                _audit_staff(self.request, "update", "client_orders", order.pk, f"Pedido #{order.pk}", ["status"])
                owner = User.objects.filter(pk=order.user_id).first() if order.user_id else None
                EmailOutbox.objects.create(
                    dedupe_key=f"order-status:{order.pk}:{order.status}:{timezone.now().isoformat()}",
                    event_type="order_status_changed", order_id=order.pk,
                    recipient=owner.email if owner else order.contact_email,
                    payload={"order_id": order.pk, "company_name": order.company_name,
                             "contact_name": owner.first_name if owner and owner.first_name else order.contact_name,
                             "status": order.status})
    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated], url_path="mine")
    def mine(self, request):
        qs = ClientOrder.objects.filter(user_id=request.user.pk, deleted_at__isnull=True).order_by("-created_at", "-id")
        return Response(self.get_serializer(qs, many=True).data)
    @action(detail=False, methods=["post"], permission_classes=[AllowAny], url_path="regret")
    def regret(self, request):
        return self._public_regret(request)
    @action(detail=False, methods=["post"], permission_classes=[AllowAny], url_path="arrepentimiento")
    def arrepentimiento_publico(self, request):
        return self._public_regret(request)
    def _public_regret(self, request):
        if not consume("order-regret", _client_ip(request), limit=5, window_seconds=3600):
            return Response({"detail": "Demasiadas solicitudes. Probá más tarde."}, status=429)
        if request.data.get("website"):
            return Response({"code": "AJR-AR-" + "0"*16, "order_id": request.data.get("order_id"),
                             "requested_at": timezone.now(), "already_requested": False}, status=202)
        verify_turnstile(request.data.get("turnstile_token"), request)
        order_id = request.data.get("order_id")
        email = str(request.data.get("contact_email") or "").strip().casefold()
        try: order = ClientOrder.objects.get(pk=int(order_id), deleted_at__isnull=True)
        except (ClientOrder.DoesNotExist, TypeError, ValueError): order = None
        if order is None or order.contact_email.casefold() != email:
            return Response({"detail": "No encontramos un pedido con esos datos."}, status=404)
        return Response(_regret_receipt(order, request, expected_email=email), status=202)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated], url_path="arrepentimiento")
    def arrepentimiento_cuenta(self, request, pk=None):
        order = self.get_object()
        if order.user_id != request.user.pk:
            return Response({"detail": "Pedido no encontrado"}, status=404)
        return Response(_regret_receipt(order, request), status=202)
    def perform_destroy(self, instance):
        with transaction.atomic():
            order = ClientOrder.objects.select_for_update().get(pk=instance.pk)
            _audit_staff(self.request, "trash", "client_orders", order.pk, f"Pedido #{order.pk}")
            order.deleted_at = timezone.now()
            order.save(update_fields=["deleted_at"])
    def update(self, request, *args, **kwargs):
        if request.user.role not in {"ADMIN", "TECHNICIAN"}: raise PermissionDenied()
        if set(request.data.keys()) != {"status"}: raise ValidationError({"detail": "Solo se permite actualizar el estado del pedido"})
        visible = self.get_object()
        partial = kwargs.pop("partial", False)
        with transaction.atomic():
            order = ClientOrder.objects.select_for_update().get(pk=visible.pk)
            serializer = self.get_serializer(order, data=request.data, partial=partial)
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
            if getattr(serializer.instance, "_prefetched_objects_cache", None): serializer.instance._prefetched_objects_cache = {}
            order = serializer.instance
        return Response(ClientOrderSerializer(order, context=self.get_serializer_context()).data)

class JobApplicationViewSet(AuditedModelViewSet):
    serializer_class = ApplicationSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    def get_permissions(self):
        if self.action == "destroy": return [IsAdminRole()]
        return [IsStaffRole()] if self.action in {"list", "retrieve", "partial_update", "update"} else [AllowAny()]
    def get_serializer_class(self):
        return ApplicationCreateSerializer if self.action == "create" else ApplicationSerializer
    def get_queryset(self):
        return JobApplication.objects.filter(deleted_at__isnull=True).order_by("-created_at", "-id")
    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        status_filter = _status_filter(JobApplication, request.query_params.get("status"))
        filtered = qs.filter(status=status_filter) if status_filter else qs
        total = filtered.count(); skip, limit = _page_args(request)
        counts = _status_counts(JobApplication)
        return Response({"total": total, "items": ApplicationSerializer(filtered[skip:skip+limit], many=True).data, "counts": counts})
    def update(self, request, *args, **kwargs):
        if set(request.data.keys()) != {"status"}: raise ValidationError({"detail": "Solo se permite actualizar el estado de la postulación"})
        return super().update(request, *args, **kwargs)
    def create(self, request, *args, **kwargs):
        ip = _client_ip(request)
        if not consume("application", ip, limit=5, window_seconds=3600):
            return Response({"detail": "Demasiados envíos. Probá más tarde."}, status=429)
        if request.data.get("website"):
            return Response({"ok": True}, status=201)
        verify_turnstile(request.data.get("turnstile_token"), request)
        payload = {k:v for k,v in request.data.items() if k not in {"turnstile_token", "website"}}
        serializer = self.get_serializer(data=payload)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            instance = serializer.save()
            EmailOutbox.objects.create(
                dedupe_key=f"application-created:{instance.pk}", event_type="application_received",
                recipient=instance.email,
                payload={"id": instance.pk, "full_name": instance.full_name, "email": instance.email,
                         "phone": instance.phone, "location": instance.location, "area": instance.area,
                         "experience_level": instance.experience_level, "linkedin_url": instance.linkedin_url,
                         "github_url": instance.github_url, "cv_url": instance.cv_url,
                         "motivation": instance.motivation, "availability": instance.availability})
        return Response({"ok": True}, status=201)
    def perform_destroy(self, instance):
        with transaction.atomic():
            application = JobApplication.objects.select_for_update().get(pk=instance.pk)
            _audit_staff(self.request, "trash", "job_applications", application.pk, application.full_name)
            application.deleted_at = timezone.now()
            application.save(update_fields=["deleted_at"])

class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]
    def create(self, request, *args, **kwargs):
        if set(request.data.keys()) != {"title", "description"}: raise ValidationError({"detail": "Campos inválidos"})
        return super().create(request, *args, **kwargs)
    def get_queryset(self):
        qs = Ticket.objects.all().order_by("-updated_at", "-id")
        if self.request.user.role not in {"ADMIN", "TECHNICIAN"}: qs = qs.filter(user_id=self.request.user.pk)
        status_filter = self.request.query_params.get("status")
        return qs.filter(status=status_filter) if status_filter else qs
    def get_serializer_class(self):
        return TicketDetailSerializer if self.action == "retrieve" or self.action in {"change_status", "approve"} else TicketSerializer
    def perform_create(self, serializer):
        with transaction.atomic():
            ticket = serializer.save(user=self.request.user)
            TicketUpdate.objects.create(ticket_id=ticket.pk, author=self.request.user, previous_status=None,
                                        new_status="PENDING", message="Ticket creado")
    def update(self, request, *args, **kwargs): raise PermissionDenied()
    @action(detail=True, methods=["patch"], permission_classes=[IsStaffRole], url_path="status")
    def change_status(self, request, pk=None):
        if not set(request.data.keys()).issubset({"status", "estimated_cost", "message"}) or "status" not in request.data:
            raise ValidationError({"detail": "Campos inválidos"})
        visible = self.get_object()
        new_status = request.data.get("status")
        if not isinstance(new_status, str): raise ValidationError({"status": "Estado inválido"})
        allowed = {
            "PENDING": {"DIAGNOSING", "CLOSED"}, "DIAGNOSING": {"WAITING_APPROVAL", "CLOSED"},
            "WAITING_APPROVAL": {"DIAGNOSING", "CLOSED"}, "APPROVED": {"IN_PROGRESS", "CLOSED"},
            "IN_PROGRESS": {"RESOLVED", "DIAGNOSING", "CLOSED"}, "RESOLVED": {"IN_PROGRESS", "CLOSED"}, "CLOSED": set(),
        }
        cost = request.data.get("estimated_cost")
        message = request.data.get("message")
        if message is not None and (not isinstance(message, str) or not message.strip() or len(message) > 1000): raise ValidationError({"message": "El mensaje debe tener entre 1 y 1000 caracteres"})
        if cost is not None:
            try: cost = float(cost)
            except (TypeError, ValueError): raise ValidationError({"estimated_cost": "El costo debe ser numérico"})
            if not 0 <= cost <= 1_000_000_000: raise ValidationError({"estimated_cost": "El costo debe estar entre 0 y 1.000.000.000"})
        with transaction.atomic():
            ticket = Ticket.objects.select_for_update().get(pk=visible.pk)
            if new_status == "APPROVED": return Response({"detail": "Solo el cliente dueño puede aprobar el presupuesto."}, status=403)
            if new_status not in allowed.get(ticket.status, set()):
                return Response({"detail": f"Transición no permitida: {ticket.status} → {new_status}."}, status=409)
            if cost is not None and new_status not in {"DIAGNOSING", "WAITING_APPROVAL"}:
                return Response({"detail": "estimated_cost solo puede definirse al diagnosticar o pedir aprobación."}, status=422)
            if new_status == "WAITING_APPROVAL" and cost is None and ticket.estimated_cost is None:
                return Response({"detail": "Debes indicar estimated_cost para pedir la aprobación del cliente."}, status=422)
            previous = ticket.status
            ticket.status = new_status
            if cost is not None: ticket.estimated_cost = cost
            ticket.save(update_fields=["status", "estimated_cost", "updated_at"])
            TicketUpdate.objects.create(ticket_id=ticket.pk, author=request.user, previous_status=previous,
                new_status=new_status, message=message or f"Estado actualizado: {previous} → {new_status}")
            _audit_staff(request, "update", "tickets", ticket.pk, ticket.title, ["status", "estimated_cost"] if cost is not None else ["status"])
        return Response(TicketDetailSerializer(ticket, context={"request": request}).data)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated], url_path="approve")
    def approve(self, request, pk=None):
        visible = self.get_object()
        if visible.user_id != request.user.pk: raise PermissionDenied("Solo el cliente dueño puede aprobar el presupuesto.")
        with transaction.atomic():
            ticket = Ticket.objects.select_for_update().get(pk=visible.pk)
            if ticket.status != "WAITING_APPROVAL": return Response({"detail": f"El ticket no está esperando aprobación (estado actual: {ticket.status})."}, status=409)
            ticket.status = "APPROVED"; ticket.save(update_fields=["status", "updated_at"])
            TicketUpdate.objects.create(ticket_id=ticket.pk, author=request.user, previous_status="WAITING_APPROVAL", new_status="APPROVED", message="Presupuesto aprobado por el cliente")
        return Response(TicketDetailSerializer(ticket, context={"request": request}).data)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated], url_path="comments")
    def comments(self, request, pk=None):
        ticket = self.get_object()
        if set(request.data.keys()) != {"content"}: raise ValidationError({"detail": "Campos inválidos"})
        raw_content = request.data.get("content")
        if not isinstance(raw_content, str): raise ValidationError({"content": "El contenido debe ser texto"})
        content = raw_content.strip()
        if not content or len(content) > 10000: raise ValidationError({"content": "El comentario debe tener entre 1 y 10000 caracteres"})
        with transaction.atomic():
            ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
            comment = TicketComment.objects.create(ticket_id=ticket.pk, author=request.user, content=content)
            ticket.updated_at = timezone.now(); ticket.save(update_fields=["updated_at"])
            _audit_staff(request, "comment", "tickets", ticket.pk, ticket.title, ["comments"])
        return Response(TicketCommentSerializer(comment).data, status=201)

class SupportTicketViewSet(viewsets.ModelViewSet):
    serializer_class = SupportTicketSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]
    def get_permissions(self):
        if self.action == "list": return [IsStaffRole()]
        return [IsAuthenticated()]
    def get_queryset(self):
        qs = SupportTicket.objects.all().order_by("-last_message_at", "-id")
        return qs if self.request.user.role in {"ADMIN", "TECHNICIAN"} else qs.filter(user_id=self.request.user.pk)
    def get_serializer_class(self):
        return SupportTicketDetailSerializer if self.action in {"retrieve", "create", "messages", "partial_update"} else SupportTicketSerializer
    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        status_filter = _status_filter(SupportTicket, request.query_params.get("status"))
        if status_filter: qs = qs.filter(status=status_filter)
        total = qs.count(); skip, limit = _page_args(request)
        counts = _status_counts(SupportTicket)
        page = qs[skip:skip+limit]
        return Response({"total": total, "items": SupportTicketSerializer(page, many=True).data, "counts": counts})
    def create(self, request, *args, **kwargs):
        if set(request.data.keys()) != {"title", "message"}: raise ValidationError({"detail": "Campos inválidos"})
        ip = _client_ip(request)
        if not consume("support", ip, limit=5, window_seconds=3600): return Response({"detail": "Demasiados intentos."}, status=429)
        raw_title, raw_message = request.data.get("title"), request.data.get("message")
        if not isinstance(raw_title, str) or not isinstance(raw_message, str): raise ValidationError({"detail": "Título o mensaje inválido"})
        title = raw_title.strip(); message = raw_message.strip()
        if not 3 <= len(title) <= 120 or not 1 <= len(message) <= 2000: raise ValidationError({"detail": "Título o mensaje inválido"})
        with transaction.atomic():
            ticket = SupportTicket.objects.create(user=request.user, title=title, status="abierto", last_message_at=timezone.now())
            SupportMessage.objects.create(ticket_id=ticket.pk, sender=request.user, content=message)
        return Response(SupportTicketDetailSerializer(ticket, context={"request": request}).data, status=201)
    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated], url_path="mine")
    def mine(self, request):
        qs = SupportTicket.objects.filter(user_id=request.user.pk).order_by("-last_message_at", "-id")[:200]
        return Response(SupportTicketSerializer(qs, many=True).data)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated], url_path="messages")
    def messages(self, request, pk=None):
        ticket = self.get_object()
        if set(request.data.keys()) != {"content"}: raise ValidationError({"detail": "Campos inválidos"})
        raw_content = request.data.get("content")
        if not isinstance(raw_content, str): raise ValidationError({"content": "El mensaje debe ser texto"})
        content = raw_content.strip()
        if not content or len(content) > 2000: raise ValidationError({"content": "El mensaje debe tener entre 1 y 2000 caracteres"})
        with transaction.atomic():
            ticket = SupportTicket.objects.select_for_update().get(pk=ticket.pk)
            trailing = list(SupportMessage.objects.filter(ticket_id=ticket.pk).order_by("-id").values_list("sender_id", flat=True)[:2])
            if ticket.status == "cerrado": return Response({"detail": "Este chat está cerrado."}, status=409)
            from_customer = request.user.pk == ticket.user_id
            if from_customer and len(trailing) == 2 and all(sender == ticket.user_id for sender in trailing):
                return Response({"detail": "Ya enviaste 2 mensajes seguidos. Esperá la respuesta del equipo."}, status=409)
            now = timezone.now()
            SupportMessage.objects.create(ticket_id=ticket.pk, sender=request.user, content=content)
            ticket.last_message_at = now; ticket.updated_at = now
            if from_customer: ticket.status = "abierto"
            else:
                ticket.status = "respondido"
                if ticket.first_response_at is None: ticket.first_response_at = now
            ticket.save(update_fields=["last_message_at", "updated_at", "status", "first_response_at"])
            _audit_staff(request, "message", "support_tickets", ticket.pk, ticket.title, ["messages", "status"])
        return Response(SupportTicketDetailSerializer(ticket, context={"request": request}).data, status=201)
    def partial_update(self, request, *args, **kwargs):
        if request.user.role not in {"ADMIN", "TECHNICIAN"}: raise PermissionDenied()
        if set(request.data.keys()) != {"status"}: raise ValidationError({"detail": "Campos inválidos"})
        visible = self.get_object(); new_status = request.data.get("status")
        if not isinstance(new_status, str): raise ValidationError({"status": "Estado inválido"})
        if new_status not in {"abierto", "respondido", "cerrado"}: raise ValidationError({"status": "Estado inválido"})
        with transaction.atomic():
            ticket = SupportTicket.objects.select_for_update().get(pk=visible.pk)
            ticket.status = new_status; ticket.save(update_fields=["status", "updated_at"])
            _audit_staff(request, "update", "support_tickets", ticket.pk, ticket.title, ["status"])
        return Response(SupportTicketDetailSerializer(ticket, context={"request": request}).data)



@api_view(["GET", "POST"])
@permission_classes([IsStaffRole])
def team_technicians(request):
    if request.method == "GET":
        users = User.objects.filter(role="TECHNICIAN").order_by("email")
        return Response(UserReadSerializer(users, many=True).data)
    if request.user.role != "ADMIN": raise PermissionDenied()
    if set(request.data.keys()) != {"email"}: raise ValidationError({"detail": "Campos inválidos"})
    raw_email = request.data.get("email")
    if not isinstance(raw_email, str): raise ValidationError({"email": "Email inválido"})
    email = raw_email.strip().lower()
    from django.core.validators import validate_email
    from django.core.exceptions import ValidationError as DjangoValidationError
    try: validate_email(email)
    except DjangoValidationError: raise ValidationError({"email": "Email inválido"}) from None
    user = User.objects.filter(email__iexact=email).first()
    if not user: return Response({"detail": "No hay ningún usuario registrado con ese email."}, status=404)
    if user.role == "ADMIN": return Response({"detail": "Esa cuenta es ADMIN."}, status=409)
    if user.role == "TECHNICIAN": return Response({"detail": "Esa cuenta ya es TECHNICIAN."}, status=409)
    with transaction.atomic():
        user.role = "TECHNICIAN"; user.save(update_fields=["role"])
        _audit_staff(request, "update", "users", user.pk, user.email, ["role"])
    return Response(UserReadSerializer(user).data, status=201)

@api_view(["DELETE"])
@permission_classes([IsAdminRole])
def remove_technician(request, user_id):
    user = User.objects.filter(pk=user_id, role="TECHNICIAN").first()
    if not user: return Response({"detail": "Esa cuenta no es TECHNICIAN."}, status=404)
    with transaction.atomic():
        user.role = "USER"; user.save(update_fields=["role"])
        _audit_staff(request, "update", "users", user.pk, user.email, ["role"])
    return Response(UserReadSerializer(user).data)

@api_view(["GET"])
@permission_classes([IsAdminRole])
def audit_logs(request):
    qs = AuditLog.objects.all()
    user_id = request.query_params.get("user_id")
    if user_id:
        try: user_id = int(user_id)
        except ValueError: raise ValidationError({"user_id": "Debe ser un identificador numérico"})
        qs = qs.filter(user_id=user_id)
    for key in ("action", "entity"):
        value = request.query_params.get(key)
        if value: qs = qs.filter(**{key: value})
    tz = ZoneInfo("America/Argentina/Buenos_Aires")
    date_from = request.query_params.get("date_from")
    date_to = request.query_params.get("date_to")
    try:
        if date_from: qs = qs.filter(created_at__gte=datetime.combine(date.fromisoformat(date_from), time.min, tzinfo=tz).astimezone(dt_timezone.utc))
        if date_to: qs = qs.filter(created_at__lt=datetime.combine(date.fromisoformat(date_to)+timedelta(days=1), time.min, tzinfo=tz).astimezone(dt_timezone.utc))
    except ValueError: raise ValidationError({"detail": "Formato de fecha inválido; usá AAAA-MM-DD"})
    q = request.query_params.get("q")
    if q: qs = qs.filter(Q(user_email__icontains=q)|Q(entity_label__icontains=q)|Q(ip__icontains=q)|Q(path__icontains=q)|Q(detail__icontains=q))
    total = qs.count(); skip, limit = _page_args(request, default_limit=25)
    rows = qs.order_by("-created_at", "-id")[skip:skip+limit]
    items = []
    for r in rows:
        local = r.created_at.astimezone(tz)
        items.append({"id": r.id, "user_id": r.user_id, "user_email": r.user_email, "user_role": r.user_role, "action": r.action, "entity": r.entity, "entity_id": r.entity_id, "entity_label": r.entity_label, "changes": r.changes, "ip": r.ip, "method": r.method, "path": r.path, "detail": r.detail, "created_at": r.created_at, "date_ar": local.strftime("%d/%m/%Y"), "time_ar": local.strftime("%H:%M:%S"), "timezone": "America/Argentina/Buenos_Aires (UTC-03:00)"})
    return Response({"total": total, "items": items})

@api_view(["GET"])
@permission_classes([IsAdminRole])
def audit_filters(request):
    users = list(AuditLog.objects.exclude(user_email__isnull=True).values("user_id", "user_email").distinct().order_by("user_email"))
    actions = list(AuditLog.objects.values_list("action", flat=True).distinct().order_by("action"))
    entities = list(AuditLog.objects.exclude(entity__isnull=True).values_list("entity", flat=True).distinct().order_by("entity"))
    return Response({"users": [{"id": row["user_id"], "email": row["user_email"]} for row in users], "actions": actions, "entities": entities})

@api_view(["GET"])
@permission_classes([IsAdminRole])
def audit_blocks(request):
    blocks = IpBlock.objects.filter(released_at__isnull=True, blocked_until__gt=timezone.now()).order_by("blocked_until")
    return Response([{"ip": b.ip, "kind": b.kind, "reason": b.reason, "blocked_until": b.blocked_until, "retry_after": max(0, int((b.blocked_until-timezone.now()).total_seconds()))} for b in blocks])

@api_view(["DELETE"])
@permission_classes([IsAdminRole])
def release_ip_block(request, ip):
    with transaction.atomic():
        count = IpBlock.objects.filter(ip=ip, released_at__isnull=True, blocked_until__gt=timezone.now()).update(released_at=timezone.now(), released_by=request.user.pk)
        if count:
            AuditLog.objects.create(user_id=request.user.pk, user_email=request.user.email, user_role=request.user.role,
                action="ip_released", entity="ip", entity_id=ip, entity_label=ip, ip=_client_ip(request),
                method="DELETE", path=request.path)
    if count:
        clear("api_flood", ip)
        clear("login_failure", ip)
        return Response(status=204)
    return Response({"detail": "Esa IP no está bloqueada."}, status=404)

@api_view(["GET"])
@permission_classes([IsAdminRole])
def list_trash(request):
    retention_days = 30
    now = timezone.now()
    orders = ClientOrder.objects.filter(deleted_at__isnull=False).order_by("-deleted_at")
    applications = JobApplication.objects.filter(deleted_at__isnull=False).order_by("-deleted_at")
    items = []
    for x in orders:
        purge_at = x.deleted_at + timedelta(days=retention_days)
        items.append({"kind": "order", "id": x.id, "title": f"Pedido #{x.id} · {x.company_name}", "subtitle": x.contact_name, "deleted_at": x.deleted_at, "purge_at": purge_at, "seconds_left": max(0, int((purge_at-now).total_seconds()))})
    for x in applications:
        purge_at = x.deleted_at + timedelta(days=retention_days)
        items.append({"kind": "application", "id": x.id, "title": x.full_name, "subtitle": x.area, "deleted_at": x.deleted_at, "purge_at": purge_at, "seconds_left": max(0, int((purge_at-now).total_seconds()))})
    return Response({"retention_days": retention_days, "items": items})

@api_view(["POST"])
@permission_classes([IsAdminRole])
def restore_trash(request, kind, item_id):
    model = ClientOrder if kind == "order" else JobApplication if kind == "application" else None
    if model is None: return Response({"detail": "Tipo inválido"}, status=404)
    with transaction.atomic():
        item = model.objects.select_for_update().filter(pk=item_id, deleted_at__isnull=False).first()
        if not item: return Response({"detail": "No está en la papelera"}, status=404)
        item.deleted_at = None; item.save(update_fields=["deleted_at"])
        _audit_staff(request, "restore", model._meta.db_table, item.pk, getattr(item, "company_name", None) or getattr(item, "full_name", None))
    return Response(status=204)


def frontend(request, path=""):
    """SPA fallback. API paths never fall through to index.html."""
    if path == "api" or path.startswith("api/"):
        raise Http404
    static_root = Path(__file__).resolve().parent.parent / "static"
    candidate = (static_root / path).resolve()
    if candidate.is_file() and static_root.resolve() in candidate.parents:
        return FileResponse(candidate.open("rb"))
    if path.startswith("assets/") or Path(path).suffix:
        raise Http404
    index = static_root / "index.html"
    if not index.is_file(): raise Http404
    response = FileResponse(index.open("rb"))
    response["Cache-Control"] = "no-cache"
    return response


@api_view(["GET", "DELETE"])
@permission_classes([IsAuthenticated])
def backup_email_state(request):
    if request.method == "GET":
        from .security.backup_email import _state
        return Response(_state(request.user.pk))
    from .security.backup_email import remove_email
    return Response(remove_email(request.user, _client_ip(request), request.data))

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def backup_email_request(request):
    from .security.backup_email import request_code
    return Response(request_code(request.user, _client_ip(request), request.data))

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def backup_email_resend(request):
    from .security.backup_email import request_code
    return Response(request_code(request.user, _client_ip(request), request.data, resend=True))

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def backup_email_verify(request):
    from .security.backup_email import verify_code
    return Response(verify_code(request.user, _client_ip(request), request.data))

