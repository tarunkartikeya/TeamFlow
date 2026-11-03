import pytest
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from apps.organizations.models import Organization
from apps.memberships.models import Role, Membership
from apps.projects.models import Project

User = get_user_model()

@pytest.mark.django_db
class TestRoleBasedAccessControl:
    def setup_method(self):
        self.owner_role, _ = Role.objects.get_or_create(name=Role.ORGANIZATION_OWNER)
        self.admin_role, _ = Role.objects.get_or_create(name=Role.ORGANIZATION_ADMIN)
        self.member_role, _ = Role.objects.get_or_create(name=Role.MEMBER)

        self.org = Organization.objects.create(name="RBAC Org", slug="rbac-org")
        
        self.owner = User.objects.create_user(email="owner@test.com", password="Password123!")
        Membership.objects.create(organization=self.org, user=self.owner, role=self.owner_role)

        self.admin = User.objects.create_user(email="admin@test.com", password="Password123!")
        Membership.objects.create(organization=self.org, user=self.admin, role=self.admin_role)

        self.member = User.objects.create_user(email="member@test.com", password="Password123!")
        Membership.objects.create(organization=self.org, user=self.member, role=self.member_role)

    def test_member_cannot_invite_employees(self):
        client = APIClient()
        client.force_authenticate(user=self.member)
        response = client.post(
            '/api/members/invite/',
            {"email": "newbie@test.com", "role_name": "MEMBER"},
            format='json',
            HTTP_X_ORGANIZATION_ID=str(self.org.id)
        )
        assert response.status_code == 403

    def test_admin_can_invite_employees(self):
        client = APIClient()
        client.force_authenticate(user=self.admin)
        response = client.post(
            '/api/members/invite/',
            {"email": "newbie@test.com", "role_name": "MEMBER"},
            format='json',
            HTTP_X_ORGANIZATION_ID=str(self.org.id)
        )
        assert response.status_code in [200, 201]

    def test_owner_can_modify_organization_settings(self):
        client = APIClient()
        client.force_authenticate(user=self.owner)
        response = client.patch(
            '/api/organizations/current/',
            {"website": "https://newsite.com"},
            format='json',
            HTTP_X_ORGANIZATION_ID=str(self.org.id)
        )
        assert response.status_code == 200
        self.org.refresh_from_db()
        assert self.org.website == "https://newsite.com"
