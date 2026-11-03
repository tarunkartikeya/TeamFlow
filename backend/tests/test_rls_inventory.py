import pytest
from django.apps import apps
from django.db import connection
from apps.common.models import TenantModel
from apps.subscriptions.models import Subscription

@pytest.mark.django_db
class TestRLSInventoryAndSecurity:
    """
    Automated audit comparing tenant-owned model inventory against PostgreSQL
    Row-Level Security policies. Fails if any tenant table is missing RLS protection.
    """

    EXPECTED_TENANT_TABLES = {
        'teamflow_subscriptions',
        'teamflow_projects',
        'teamflow_tasks',
        'teamflow_task_comments',
        'teamflow_invoices',
        'teamflow_invoice_items',
        'teamflow_payments',
        'teamflow_usage_counters',
        'teamflow_usage_records',
        'teamflow_notifications',
        'teamflow_audit_logs',
        'teamflow_invitations',
        'teamflow_memberships',
    }

    REQUIRED_POLICIES = {
        'tenant_select_policy',
        'tenant_insert_policy',
        'tenant_update_policy',
        'tenant_delete_policy',
    }

    def test_all_tenant_models_identified(self):
        """Verify that every model inheriting from TenantModel or holding organization is cataloged."""
        discovered_tables = set()
        for model in apps.get_models():
            if hasattr(model, 'organization') or issubclass(model, TenantModel):
                discovered_tables.add(model._meta.db_table)

        # Ensure subscriptions is explicitly cataloged
        assert 'teamflow_subscriptions' in discovered_tables

        # Check all discovered tables match our expected inventory
        missing = discovered_tables - self.EXPECTED_TENANT_TABLES
        assert not missing, f"Discovered tenant tables missing from audit inventory: {missing}"

    def test_database_rls_policies_coverage(self):
        """
        Queries PostgreSQL catalog (pg_tables and pg_policies) to verify:
        1. rowsecurity = true on all tenant tables
        2. All 4 CRUD policies (SELECT, INSERT, UPDATE, DELETE) are installed
        """
        if connection.vendor != 'postgresql':
            pytest.skip("PostgreSQL catalog inspection requires a PostgreSQL connection.")

        with connection.cursor() as cursor:
            # 1. Verify RLS is enabled on all tables
            cursor.execute("""
                SELECT tablename, rowsecurity 
                FROM pg_tables 
                WHERE schemaname = 'public' 
                  AND tablename = ANY(%s);
            """, [list(self.EXPECTED_TENANT_TABLES)])
            rows = cursor.fetchall()
            rls_enabled_tables = {row[0] for row in rows if row[1] is True}

            unprotected = self.EXPECTED_TENANT_TABLES - rls_enabled_tables
            assert not unprotected, f"CRITICAL: Tenant tables missing Row-Level Security: {unprotected}"

            # 2. Verify all 4 CRUD policies exist for each table
            cursor.execute("""
                SELECT tablename, policyname 
                FROM pg_policies 
                WHERE schemaname = 'public' 
                  AND tablename = ANY(%s);
            """, [list(self.EXPECTED_TENANT_TABLES)])
            policy_rows = cursor.fetchall()
            
            policies_by_table = {}
            for tbl, pol in policy_rows:
                policies_by_table.setdefault(tbl, set()).add(pol)

            for table in self.EXPECTED_TENANT_TABLES:
                installed_policies = policies_by_table.get(table, set())
                missing_policies = self.REQUIRED_POLICIES - installed_policies
                assert not missing_policies, f"Table {table} missing required RLS policies: {missing_policies}"

    def test_set_tenant_context_prevents_privilege_escalation(self):
        """
        Verifies that set_tenant_context rejects unauthorized tenant IDs
        and does not permit callers to arbitrarily claim superadmin privileges.
        """
        if connection.vendor != 'postgresql':
            pytest.skip("Requires PostgreSQL stored procedure.")

        from apps.organizations.models import Organization
        from apps.accounts.models import User
        from apps.memberships.models import Role, Membership

        org_a = Organization.objects.create(name="Escalation Test A", slug="esc-a")
        org_b = Organization.objects.create(name="Escalation Test B", slug="esc-b")

        user_standard = User.objects.create_user(email="standard@test.com", password="Password123!")
        role_member, _ = Role.objects.get_or_create(name=Role.MEMBER)
        Membership.objects.create(organization=org_a, user=user_standard, role=role_member)

        with connection.cursor() as cursor:
            # 1. Standard user attempting to set context to Org A (authorized)
            cursor.execute("SELECT set_tenant_context(%s, %s);", [str(user_standard.id), str(org_a.id)])
            assert cursor.fetchone()[0] is True

            cursor.execute("SELECT is_platform_superadmin();")
            assert cursor.fetchone()[0] is False, "Standard user must not gain superadmin status"

            # 2. Standard user attempting to set context to Org B (unauthorized foreign tenant)
            cursor.execute("SELECT set_tenant_context(%s, %s);", [str(user_standard.id), str(org_b.id)])
            assert cursor.fetchone()[0] is False, "Unauthorized tenant access must return false"

            cursor.execute("SELECT current_tenant_uuid();")
            assert cursor.fetchone()[0] is None, "Tenant context must be reset upon authorization failure"
