import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from apps.organizations.models import Organization

User = get_user_model()

@pytest.mark.django_db
class TestAuthentication:
    def setup_method(self):
        self.client = APIClient()

    def test_user_and_organization_registration(self):
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "johndoe@example.com",
            "password": "SecurePassword123!",
            "organization_name": "Apex Corporation"
        }
        url = reverse('auth-register')
        response = self.client.post(url, data, format='json')
        assert response.status_code == 201
        assert "access" in response.data
        assert "refresh" in response.data
        assert User.objects.filter(email="johndoe@example.com").exists()
        assert Organization.objects.filter(name="Apex Corporation").exists()

    def test_login_valid_credentials(self):
        user = User.objects.create_user(email="login_test@example.com", password="StrongPassword123!")
        url = reverse('auth-login')
        response = self.client.post(url, {"email": "login_test@example.com", "password": "StrongPassword123!"}, format='json')
        assert response.status_code == 200
        assert "access" in response.data
        assert "refresh" in response.data

    def test_login_invalid_password_rejected(self):
        User.objects.create_user(email="user_invalid@example.com", password="CorrectPassword123!")
        url = reverse('auth-login')
        response = self.client.post(url, {"email": "user_invalid@example.com", "password": "WrongPassword!"}, format='json')
        assert response.status_code == 401

    def test_unauthenticated_request_rejected(self):
        url = reverse('project-list')
        response = self.client.get(url)
        assert response.status_code == 401
