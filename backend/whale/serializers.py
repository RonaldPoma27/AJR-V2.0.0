import re
from rest_framework import serializers
from django.utils import timezone
from .models import (User, Service, PortfolioItem, PortfolioMedia, BlogPost, Partner, ClientOrder,
                     JobApplication, Ticket, TicketComment, TicketUpdate, SupportTicket,
                     SupportMessage, AgileProject)

_UPPER = re.compile(r"[A-Z]")
_DIGIT = re.compile(r"\d")
_SPECIAL = re.compile(r"[^A-Za-z0-9\s]")


def validate_new_password(value):
    if len(value) < 8:
        raise serializers.ValidationError("La contraseña debe tener al menos 8 caracteres")
    if len(value.encode("utf-8")) > 72:
        raise serializers.ValidationError("La contraseña no puede superar 72 bytes")
    if not (_UPPER.search(value) and _DIGIT.search(value) and _SPECIAL.search(value)):
        raise serializers.ValidationError("La contraseña requiere una mayúscula, un número y un carácter especial")
    return value

class UserReadSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "full_name", "role")

class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(min_length=8, max_length=72, write_only=True)
    first_name = serializers.CharField(max_length=75, required=False, allow_blank=True, allow_null=True)
    last_name = serializers.CharField(max_length=75, required=False, allow_blank=True, allow_null=True)
    turnstile_token = serializers.CharField(max_length=4096, required=False, allow_blank=True, write_only=True)
    def validate_password(self, value): return validate_new_password(value)
    def validate_email(self, value): return value.strip().lower()
    def validate_first_name(self, value): return value.strip() or None if value else None
    def validate_last_name(self, value): return value.strip() or None if value else None
    def create(self, validated_data):
        validated_data.pop("turnstile_token", None)
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, role="USER", **validated_data)

class ProfileSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(min_length=1, max_length=75, trim_whitespace=True)
    last_name = serializers.CharField(min_length=1, max_length=75, trim_whitespace=True)
    class Meta:
        model = User
        fields = ("first_name", "last_name")

class ServiceSerializer(serializers.ModelSerializer):
    image_url = serializers.CharField(max_length=500, required=False, allow_null=True, allow_blank=True)
    class Meta: model = Service; fields = "__all__"; read_only_fields = ("id", "created_at")
    def validate_title(self, value):
        value = value.strip()
        if not value: raise serializers.ValidationError("El título es obligatorio")
        return value
    def validate_description(self, value):
        value = value.strip()
        if not value: raise serializers.ValidationError("La descripción es obligatoria")
        return value
    def validate_image_url(self, value): return _valid_optional_url(value, 500)
import re
from django.db import transaction

class PortfolioMediaInputSerializer(serializers.Serializer):
    url = serializers.CharField(max_length=1000)
    media_type = serializers.ChoiceField(choices=("image", "video", "file"), default="image")
    caption = serializers.CharField(max_length=300, required=False, allow_null=True, allow_blank=True)
    public_id = serializers.CharField(max_length=300, required=False, allow_null=True, allow_blank=True)
    def validate_url(self, value):
        value = value.strip()
        if not value.lower().startswith(("http://", "https://")) or " " in value:
            raise serializers.ValidationError("La URL debe empezar con http:// o https:// y no tener espacios")
        return value
    def validate_caption(self, value): return value.strip() or None if value is not None else None
    def validate_public_id(self, value): return value.strip() or None if value is not None else None

class PortfolioMediaReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioMedia
        fields = ("id", "url", "media_type", "caption", "public_id", "position", "created_at")
        read_only_fields = fields

class PortfolioTextMarkSerializer(serializers.Serializer):
    start = serializers.IntegerField(min_value=0)
    end = serializers.IntegerField(min_value=1)
    bold = serializers.BooleanField(default=False)
    italic = serializers.BooleanField(default=False)
    underline = serializers.BooleanField(default=False)
    color = serializers.CharField(max_length=7, required=False, allow_null=True, allow_blank=True)
    gradient_start = serializers.CharField(max_length=7, required=False, allow_null=True, allow_blank=True)
    gradient_end = serializers.CharField(max_length=7, required=False, allow_null=True, allow_blank=True)
    def validate(self, attrs):
        if attrs["end"] <= attrs["start"]: raise serializers.ValidationError("El rango de formato debe tener una longitud positiva")
        for key in ("color", "gradient_start", "gradient_end"):
            value = attrs.get(key)
            if value is not None and not re.fullmatch(r"#[0-9a-fA-F]{6}", value): raise serializers.ValidationError({key: "El color debe usar HEX #RRGGBB"})
        if bool(attrs.get("gradient_start")) != bool(attrs.get("gradient_end")): raise serializers.ValidationError("Un degradado requiere sus dos colores")
        return attrs

class PortfolioStyleSerializer(serializers.Serializer):
    background_color = serializers.CharField(max_length=7, default="#151515")
    border_color = serializers.CharField(max_length=7, default="#383838")
    accent_color = serializers.CharField(max_length=7, default="#22D3EE")
    text_color = serializers.CharField(max_length=7, default="#F3F4F6")
    def validate(self, attrs):
        for key, value in attrs.items():
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", value): raise serializers.ValidationError({key: "El color debe usar HEX #RRGGBB"})
        return attrs

BLOCK_LIMITS = {"small": 140, "medium": 280, "large": 520, "wide": 640, "tall": 420, "full": 900}
class PortfolioBlockSerializer(serializers.Serializer):
    id = serializers.CharField(max_length=64, allow_blank=False)
    type = serializers.ChoiceField(choices=("text", "image", "video", "file"))
    size = serializers.ChoiceField(choices=tuple(BLOCK_LIMITS), default="medium")
    text = serializers.CharField(max_length=900, required=False, allow_blank=True, default="", trim_whitespace=False)
    url = serializers.CharField(max_length=1000, required=False, allow_null=True, allow_blank=True)
    caption = serializers.CharField(max_length=300, required=False, allow_null=True, allow_blank=True)
    background_color = serializers.CharField(max_length=7, default="#1B1B1B")
    border_color = serializers.CharField(max_length=7, default="#383838")
    text_color = serializers.CharField(max_length=7, default="#F3F4F6")
    gradient_start = serializers.CharField(max_length=7, required=False, allow_null=True, allow_blank=True)
    gradient_end = serializers.CharField(max_length=7, required=False, allow_null=True, allow_blank=True)
    fit = serializers.ChoiceField(choices=("contain", "cover"), default="contain")
    marks = PortfolioTextMarkSerializer(many=True, required=False, default=list, max_length=100)
    def validate(self, attrs):
        attrs["caption"] = (attrs.get("caption") or None)
        attrs["url"] = attrs.get("url") or None
        attrs["gradient_start"] = attrs.get("gradient_start") or None
        attrs["gradient_end"] = attrs.get("gradient_end") or None
        kind = attrs["type"]; size = attrs.get("size", "medium"); content = attrs.get("text", "")
        url = attrs.get("url")
        if kind == "text":
            if not content.strip(): raise serializers.ValidationError({"text": "Los bloques de texto no pueden estar vacíos"})
            if len(content) > BLOCK_LIMITS[size]: raise serializers.ValidationError({"text": f"El bloque {size} admite hasta {BLOCK_LIMITS[size]} caracteres"})
            if url is not None: raise serializers.ValidationError({"url": "Un bloque de texto no admite URL"})
            if any(mark["end"] > len(content) for mark in attrs.get("marks", [])): raise serializers.ValidationError({"marks": "El formato excede la longitud del texto"})
        else:
            if not url: raise serializers.ValidationError({"url": "Los bloques multimedia requieren una URL"})
            if not url.lower().startswith(("http://", "https://")) or " " in url: raise serializers.ValidationError({"url": "La URL debe empezar con http:// o https:// y no tener espacios"})
        for key in ("background_color", "border_color", "text_color", "gradient_start", "gradient_end"):
            value = attrs.get(key)
            if value is not None and not re.fullmatch(r"#[0-9a-fA-F]{6}", value): raise serializers.ValidationError({key: "El color debe usar HEX #RRGGBB"})
        if bool(attrs.get("gradient_start")) != bool(attrs.get("gradient_end")): raise serializers.ValidationError("Un degradado requiere sus dos colores")
        return attrs

class PortfolioSerializer(serializers.ModelSerializer):
    description = serializers.CharField(max_length=320, required=False, allow_blank=True, default="")
    media = PortfolioMediaInputSerializer(many=True, required=False)
    style = PortfolioStyleSerializer(required=False, default=dict)
    blocks = PortfolioBlockSerializer(many=True, required=False, default=list, max_length=40)
    image_url = serializers.CharField(max_length=500, required=False, allow_null=True, allow_blank=True, write_only=True)
    class Meta:
        model = PortfolioItem
        fields = "__all__"
        read_only_fields = ("id", "position", "created_at")
        extra_kwargs = {
            "title": {"min_length": 1, "max_length": 200},
            "description": {"required": False, "allow_blank": True, "max_length": 320},
            "status": {"required": False, "default": "en_progreso"},
            "client_name": {"required": False, "allow_null": True, "allow_blank": True},
            "project_url": {"required": False, "allow_null": True, "allow_blank": True},
            "logo_url": {"required": False, "allow_null": True, "allow_blank": True},
        }
    def validate_project_url(self, value): return _valid_optional_url(value, 500)
    def validate_logo_url(self, value): return _valid_optional_url(value, 1000)
    def validate_client_name(self, value): return value.strip() or None if value is not None else None
    def validate_image_url(self, value): return _valid_optional_url(value, 500)
    def validate_media(self, value):
        if len(value) > 30: raise serializers.ValidationError("La galería admite hasta 30 archivos")
        return value
    def validate(self, attrs):
        legacy_image = attrs.get("image_url")
        media = attrs.get("media")
        if legacy_image and not media: attrs["media"] = [{"url": legacy_image, "media_type": "image", "caption": None, "public_id": None}]
        return attrs
    def _write_media(self, item, media):
        PortfolioMedia.objects.filter(item_id=item.pk).delete()
        PortfolioMedia.objects.bulk_create([
            PortfolioMedia(item_id=item.pk, url=row["url"], media_type=row.get("media_type", "image"),
                caption=row.get("caption") or None, public_id=row.get("public_id") or None, position=index)
            for index, row in enumerate(media)
        ])
    def create(self, validated_data):
        media = validated_data.pop("media", [])
        validated_data.pop("image_url", None)
        with transaction.atomic():
            item = PortfolioItem.objects.create(**validated_data)
            self._write_media(item, media)
        return item
    def update(self, instance, validated_data):
        media = validated_data.pop("media", None)
        validated_data.pop("image_url", None)
        with transaction.atomic():
            instance = super().update(instance, validated_data)
            if media is not None: self._write_media(instance, media)
        return instance
    def to_representation(self, instance):
        data = super().to_representation(instance)
        media = PortfolioMedia.objects.filter(item_id=instance.pk).order_by("position", "id")
        data["media"] = PortfolioMediaReadSerializer(media, many=True).data
        data["image_url"] = next((row.url for row in media if row.media_type == "image"), None)
        return data

def _valid_optional_url(value, maximum):
    if value in (None, ""): return None
    value = value.strip()
    if len(value) > maximum or not value.lower().startswith(("http://", "https://")) or " " in value:
        raise serializers.ValidationError("La URL debe empezar con http:// o https:// y respetar el largo máximo")
    return value

class BlogSerializer(serializers.ModelSerializer):
    image_url = serializers.CharField(max_length=500, required=False, allow_null=True, allow_blank=True)
    class Meta: model = BlogPost; fields = "__all__"; read_only_fields = ("id", "created_at")
    def validate_title(self, value):
        value = value.strip()
        if not value: raise serializers.ValidationError("El título es obligatorio")
        return value
    def validate_content(self, value):
        value = value.strip()
        if not value: raise serializers.ValidationError("El contenido es obligatorio")
        return value
    def validate_image_url(self, value): return _valid_optional_url(value, 500)
class PartnerSerializer(serializers.ModelSerializer):
    logo_url = serializers.CharField(max_length=500, required=False, allow_null=True, allow_blank=True)
    class Meta: model = Partner; fields = "__all__"; read_only_fields = ("id", "created_at", "updated_at")
    def validate_name(self, value):
        value = value.strip()
        if not value: raise serializers.ValidationError("El nombre es obligatorio")
        return value
    def validate_industry(self, value):
        value = value.strip()
        if not value: raise serializers.ValidationError("El rubro es obligatorio")
        return value
    def validate_logo_url(self, value): return _valid_optional_url(value, 500)
class ClientOrderSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    contact_email = serializers.EmailField(max_length=320)
    contact_phone = serializers.CharField(max_length=50, required=False, allow_null=True, allow_blank=True)
    class Meta:
        model = ClientOrder
        fields = ("id", "user_id", "company_name", "contact_name", "contact_email", "contact_phone", "industry", "problem_description", "regret_requested_at", "regret_code", "status", "created_at", "updated_at")
        read_only_fields = ("id", "user_id", "status", "created_at", "updated_at", "regret_requested_at", "regret_code")
    def validate_contact_phone(self, value):
        if value is not None and (len(value) > 50 or any(ch not in "+-() .0123456789" for ch in value)):
            raise serializers.ValidationError("El teléfono solo puede tener números, espacios y + - ( )")
        return value or None
    def validate_company_name(self, value):
        if not value.strip(): raise serializers.ValidationError("La empresa es obligatoria")
        return value.strip()
    def validate_contact_name(self, value):
        if not value.strip(): raise serializers.ValidationError("El nombre de contacto es obligatorio")
        return value.strip()
    def validate_industry(self, value):
        if not value.strip(): raise serializers.ValidationError("El rubro es obligatorio")
        return value.strip()
    def validate_problem_description(self, value):
        value = value.strip()
        if not 10 <= len(value) <= 5000: raise serializers.ValidationError("Describí el problema con entre 10 y 5000 caracteres")
        return value

class ClientOrderStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClientOrder
        fields = ("status",)

class ApplicationCreateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(max_length=320)
    phone = serializers.CharField(max_length=50, required=False, allow_null=True, allow_blank=True)
    experience_level = serializers.CharField(max_length=30, required=False, allow_null=True, allow_blank=True)
    availability = serializers.CharField(max_length=30, required=False, allow_null=True, allow_blank=True)
    linkedin_url = serializers.CharField(max_length=500, required=False, allow_null=True, allow_blank=True)
    github_url = serializers.CharField(max_length=500, required=False, allow_null=True, allow_blank=True)
    cv_url = serializers.CharField(max_length=500, required=False, allow_null=True, allow_blank=True)
    turnstile_token = serializers.CharField(max_length=4096, required=False, allow_blank=True, write_only=True)
    website = serializers.CharField(max_length=500, required=False, allow_blank=True, write_only=True)
    class Meta:
        model = JobApplication
        fields = ("full_name", "email", "phone", "location", "area", "experience_level", "linkedin_url", "github_url", "cv_url", "motivation", "availability", "consent", "turnstile_token", "website")
    def validate_full_name(self, value):
        if len(value.strip()) < 2: raise serializers.ValidationError("Ingresá tu nombre completo")
        return value.strip()
    def validate_location(self, value):
        if len(value.strip()) < 2: raise serializers.ValidationError("Ingresá ciudad y país")
        return value.strip()
    def validate_area(self, value):
        allowed = {"Desarrollo Backend", "Desarrollo Frontend", "Datos e IA", "Diseño UI/UX", "Comercial/Ventas", "Otro"}
        if value not in allowed: raise serializers.ValidationError("Área inválida")
        return value
    def validate_experience_level(self, value):
        allowed = {None, "", "Estudiante", "Junior", "Semi-senior", "Senior"}
        if value not in allowed: raise serializers.ValidationError("Nivel de experiencia inválido")
        return value or None
    def validate_availability(self, value):
        allowed = {None, "", "Full-time", "Part-time", "Freelance", "A definir"}
        if value not in allowed: raise serializers.ValidationError("Disponibilidad inválida")
        return value or None
    def validate_motivation(self, value):
        value = value.strip()
        if not 30 <= len(value) <= 3000: raise serializers.ValidationError("La motivación debe tener entre 30 y 3000 caracteres")
        return value
    def validate_consent(self, value):
        if not value: raise serializers.ValidationError("Tenés que aceptar el tratamiento de tus datos personales")
        return True
    def validate_phone(self, value):
        if value and (len(value) > 50 or any(ch not in "+-() .0123456789" for ch in value)):
            raise serializers.ValidationError("El teléfono solo puede tener números, espacios y + - ( )")
        return value or None
    def validate_linkedin_url(self, value): return _validate_optional_url(value)
    def validate_github_url(self, value): return _validate_optional_url(value)
    def validate_cv_url(self, value): return _validate_optional_url(value)
    def create(self, validated_data):
        validated_data.pop("turnstile_token", None); validated_data.pop("website", None)
        validated_data["consent_at"] = timezone.now()
        return super().create(validated_data)

def _validate_optional_url(value):
    if not value: return None
    value = value.strip()
    if len(value) > 500 or not value.lower().startswith(("https://", "http://")) or " " in value:
        raise serializers.ValidationError("El link debe empezar con http:// o https://")
    return value

class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobApplication
        fields = "__all__"
        read_only_fields = tuple(f.name for f in JobApplication._meta.fields if f.name != "status")

class TicketSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    owner = UserReadSerializer(source="user", read_only=True)
    class Meta:
        model = Ticket
        fields = ("id", "user_id", "owner", "title", "description", "status", "estimated_cost", "created_at", "updated_at")
        read_only_fields = ("id", "user_id", "owner", "status", "estimated_cost", "created_at", "updated_at")
    def validate_title(self, value):
        value = value.strip()
        if not 3 <= len(value) <= 200: raise serializers.ValidationError("El título debe tener entre 3 y 200 caracteres")
        return value
    def validate_description(self, value):
        value = value.strip()
        if not 1 <= len(value) <= 10000: raise serializers.ValidationError("La descripción debe tener entre 1 y 10000 caracteres")
        return value
class SupportTicketSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    owner = UserReadSerializer(source="user", read_only=True)
    class Meta:
        model = SupportTicket
        fields = ("id", "user_id", "owner", "title", "status", "created_at", "updated_at", "last_message_at", "first_response_at")
        read_only_fields = ("id", "user_id", "owner", "status", "created_at", "updated_at", "last_message_at", "first_response_at")
class AgileProjectSerializer(serializers.ModelSerializer):
    class Meta: model = AgileProject; fields = "__all__"

from .models import SupportMessage, TicketComment, TicketUpdate

class SupportMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()
    from_customer = serializers.SerializerMethodField()
    class Meta: model = SupportMessage; fields = ("id", "ticket_id", "sender_id", "sender_name", "from_customer", "content", "created_at")
    def get_sender_name(self, obj): return obj.sender.full_name or "Usuario"
    def get_from_customer(self, obj): return obj.sender_id == obj.ticket.user_id

class SupportTicketDetailSerializer(serializers.ModelSerializer):
    owner = UserReadSerializer(source="user", read_only=True)
    messages = serializers.SerializerMethodField()
    can_send = serializers.SerializerMethodField()
    block_reason = serializers.SerializerMethodField()
    class Meta: model = SupportTicket; fields = ("id", "user_id", "owner", "title", "status", "last_message_at", "first_response_at", "created_at", "updated_at", "messages", "can_send", "block_reason")
    def _trailing_customer_messages(self, obj):
        trailing = 0
        for message in SupportMessage.objects.filter(ticket_id=obj.pk).order_by("-id")[:2]:
            if message.sender_id != obj.user_id: break
            trailing += 1
        return trailing
    def get_messages(self, obj):
        return SupportMessageSerializer(SupportMessage.objects.filter(ticket_id=obj.pk).select_related("sender", "ticket").order_by("id"), many=True, context=self.context).data
    def get_can_send(self, obj):
        user = self.context["request"].user
        return obj.status != "cerrado" and (user.role in {"ADMIN", "TECHNICIAN"} or self._trailing_customer_messages(obj) < 2)
    def get_block_reason(self, obj):
        if obj.status == "cerrado": return "closed"
        user = self.context["request"].user
        if user.pk == obj.user_id and self._trailing_customer_messages(obj) >= 2: return "awaiting_support"
        return None

class TicketCommentSerializer(serializers.ModelSerializer):
    author = UserReadSerializer(read_only=True)
    class Meta: model = TicketComment; fields = ("id", "ticket_id", "author", "content", "created_at")
class TicketUpdateSerializer(serializers.ModelSerializer):
    author = UserReadSerializer(read_only=True)
    class Meta: model = TicketUpdate; fields = ("id", "ticket_id", "author", "previous_status", "new_status", "message", "created_at")
class TicketDetailSerializer(TicketSerializer):
    updates = serializers.SerializerMethodField()
    comments = serializers.SerializerMethodField()
    class Meta: model = Ticket; fields = ("id", "user_id", "owner", "title", "description", "status", "estimated_cost", "created_at", "updated_at", "updates", "comments")
    def get_updates(self, obj): return TicketUpdateSerializer(TicketUpdate.objects.filter(ticket_id=obj.pk).order_by("id"), many=True).data
    def get_comments(self, obj): return TicketCommentSerializer(TicketComment.objects.filter(ticket_id=obj.pk).order_by("id"), many=True).data
