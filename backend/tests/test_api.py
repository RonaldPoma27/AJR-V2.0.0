import bcrypt
import pytest
from rest_framework.test import APIClient
from django.test import override_settings
from whale.models import User, Ticket, PortfolioItem, PortfolioMedia
from whale.security.jwt import issue_access_token
from whale.serializers import PortfolioSerializer

pytestmark = pytest.mark.django_db


def test_health_is_public_and_reports_database():
    response = APIClient().get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@override_settings(TURNSTILE_SECRET_KEY="")
def test_registration_never_accepts_privileged_role():
    client = APIClient()
    response = client.post("/api/auth/register", {
        "email": "new-user@example.com",
        "password": "StrongPass1!",
        "first_name": "New",
        "last_name": "User",
        "role": "ADMIN",
    }, format="json")
    assert response.status_code == 201
    assert response.json()["role"] == "USER"
    assert User.objects.get(email="new-user@example.com").role == "USER"


def test_legacy_bcrypt_password_is_upgraded_after_successful_login():
    legacy = bcrypt.hashpw(b"StrongPass1!", bcrypt.gensalt(rounds=12)).decode("ascii")
    User.objects.create(email="legacy@example.com", password=legacy, role="USER")
    response = APIClient().post("/api/auth/login", {
        "username": "legacy@example.com", "password": "StrongPass1!"
    }, format="json")
    assert response.status_code == 200
    user = User.objects.get(email="legacy@example.com")
    assert user.password.startswith("pbkdf2_sha256$")


def test_user_cannot_read_another_users_ticket():
    owner = User.objects.create_user("owner@example.com", "OwnerPass1!", role="USER")
    other = User.objects.create_user("other@example.com", "OtherPass1!", role="USER")
    ticket = Ticket.objects.create(user=owner, title="Ticket privado", description="Detalle privado")
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {issue_access_token(other)}")
    response = client.get(f"/api/tickets/{ticket.pk}")
    assert response.status_code == 404


def test_portfolio_serializer_persists_media_and_legacy_image_url():
    serializer = PortfolioSerializer(data={
        "title": "Proyecto Whale",
        "description": "Proyecto de prueba",
        "status": "en_progreso",
        "media": [{"url": "https://cdn.example.com/cover.webp", "media_type": "image", "caption": "Portada"}],
        "style": {"background_color": "#151515", "border_color": "#383838", "accent_color": "#22D3EE", "text_color": "#F3F4F6"},
        "blocks": [],
    })
    assert serializer.is_valid(), serializer.errors
    item = serializer.save()
    assert PortfolioMedia.objects.filter(item_id=item.pk).count() == 1
    data = PortfolioSerializer(item).data
    assert data["image_url"] == "https://cdn.example.com/cover.webp"
    assert data["media"][0]["caption"] == "Portada"
