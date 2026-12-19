"""Tests de contrato mínimos del backend Whale; requieren Django + DRF instalados."""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from whale.models import User


@override_settings(SECURE_SSL_REDIRECT=False)
class AuthenticationContractTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_contract(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "ok")

    def test_me_requires_bearer_token(self):
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)

    def test_registration_never_accepts_privileged_role(self):
        response = self.client.post("/api/auth/register", {
            "email": "user@example.test",
            "password": "SecurePass1!",
            "role": "ADMIN",
        }, format="json")
        # Missing Turnstile is accepted only in DEBUG; the role is ignored regardless.
        if response.status_code == 201:
            self.assertEqual(response.data["role"], "USER")
        else:
            self.assertIn(response.status_code, (400, 503))

    def test_user_role_values_are_limited(self):
        user = User.objects.create_user(email="member@example.test", password="SecurePass1!", role="USER")
        self.assertEqual(user.role, "USER")
        self.assertFalse(user.is_staff)
