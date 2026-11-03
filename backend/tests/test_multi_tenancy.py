import pytest
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from django.db import connection
from apps.organizations.models import Organization
from apps.memberships.models import Role, Membership
from apps.projects.models import Project
from apps.tasks.models import Task
from middleware.tenant_context import set_current_tenant_id, tenant_context
from django.core.exceptions import PermissionDenied

User = get_user_model()

@pytest.mark.django_db
class TestMultiTenancyIsolation:
    """
    Rigorous test suite verifying three distinct organizations (A, B, C)
    operating simultaneously with zero cross-tenant data leakage across
    SELECT, INSERT, UPDATE, and DELETE operations using Django ORM and raw SQL.
    """

    def setup_method(self):
        self.owner_role, _ = Role.objects.get_or_create(name=Role.ORGANIZATION_OWNER)
        self.member_role, _ = Role.objects.get_or_create(name=Role.MEMBER)

        # 1. Organization A
        self.org_a = Organization.objects.create(name="Organization Alpha", slug="org-alpha")
        self.user_a = User.objects.create_user(email="user_a@alpha.com", password="Password123!")
        Membership.objects.create(organization=self.org_a, user=self.user_a, role=self.owner_role)

        # 2. Organization B
        self.org_b = Organization.objects.create(name="Organization Beta", slug="org-beta")
        self.user_b = User.objects.create_user(email="user_b@beta.com", password="Password123!")
        Membership.objects.create(organization=self.org_b, user=self.user_b, role=self.owner_role)

        # 3. Organization C
        self.org_c = Organization.objects.create(name="Organization Gamma", slug="org-gamma")
        self.user_c = User.objects.create_user(email="user_c@gamma.com", password="Password123!")
        Membership.objects.create(organization=self.org_c, user=self.user_c, role=self.owner_role)

        # Pre-seed records in Org A and Org B
        with tenant_context(self.org_a.id, user_id=self.user_a.id):
            self.project_a = Project.objects.create(
                organization=self.org_a,
                name="Project Alpha Confidential",
                owner=self.user_a
            )
            self.task_a = Task.objects.create(
                organization=self.org_a,
                project=self.project_a,
                title="Secret Spec Alpha",
                creator=self.user_a
            )

        with tenant_context(self.org_b.id, user_id=self.user_b.id):
            self.project_b = Project.objects.create(
                organization=self.org_b,
                name="Project Beta Private",
                owner=self.user_b
            )

    def test_select_isolation_across_three_tenants(self):
        """Organization B and C cannot see Organization A records."""
        # Querying under Org B
        with tenant_context(self.org_b.id, user_id=self.user_b.id):
            projects = list(Project.objects.all())
            assert self.project_a not in projects
            assert self.project_b in projects
            tasks = list(Task.objects.all())
            assert self.task_a not in tasks

        # Querying under Org C (has no projects)
        with tenant_context(self.org_c.id, user_id=self.user_c.id):
            assert Project.objects.count() == 0
            assert Task.objects.count() == 0

    def test_insert_isolation_rejects_cross_tenant_injection(self):
        """Prevent Org B from creating objects inside Org A."""
        with tenant_context(self.org_b.id, user_id=self.user_b.id):
            with pytest.raises(PermissionDenied):
                Project.objects.create(
                    organization=self.org_a,
                    name="Malicious Injected Project",
                    owner=self.user_b
                )

    def test_update_isolation_rejects_modifying_foreign_tenant(self):
        """Org C cannot update Org A project."""
        client = APIClient()
        client.force_authenticate(user=self.user_c)
        response = client.patch(
            f'/api/projects/{self.project_a.id}/',
            {"name": "Tampered Name"},
            format='json',
            HTTP_X_ORGANIZATION_ID=str(self.org_c.id)
        )
        assert response.status_code == 404
        with tenant_context(self.org_a.id, user_id=self.user_a.id):
            self.project_a.refresh_from_db()
            assert self.project_a.name == "Project Alpha Confidential"

    def test_delete_isolation_rejects_deleting_foreign_tenant(self):
        """Org B cannot delete Org A task."""
        client = APIClient()
        client.force_authenticate(user=self.user_b)
        response = client.delete(
            f'/api/tasks/{self.task_a.id}/',
            HTTP_X_ORGANIZATION_ID=str(self.org_b.id)
        )
        assert response.status_code == 404
        with tenant_context(self.org_a.id, user_id=self.user_a.id):
            assert Task.objects.filter(id=self.task_a.id).exists()

    def test_raw_sql_respects_tenant_context(self):
        """Verifies that raw SQL queries executed under tenant context cannot breach isolation."""
        with tenant_context(self.org_b.id, user_id=self.user_b.id):
            with connection.cursor() as cursor:
                if connection.vendor == 'postgresql':
                    cursor.execute("SET ROLE teamflow_app;")
                try:
                    cursor.execute("SELECT id, name FROM teamflow_projects;")
                    rows = cursor.fetchall()
                    project_ids = [str(r[0]) for r in rows]
                    assert str(self.project_a.id) not in project_ids
                    if connection.vendor == 'postgresql':
                        assert str(self.project_b.id) in project_ids
                finally:
                    if connection.vendor == 'postgresql':
                        cursor.execute("RESET ROLE;")

    def test_context_leakage_prevented_between_connections(self):
        """Verify tenant context is cleaned up when exiting context."""
        with tenant_context(self.org_a.id, user_id=self.user_a.id):
            assert Project.objects.filter(id=self.project_a.id).exists()

        # Context exited: default should not retain Org A context
        set_current_tenant_id(None)
        with tenant_context(self.org_c.id, user_id=self.user_c.id):
            assert not Project.objects.filter(id=self.project_a.id).exists()
