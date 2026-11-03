from django.db import migrations

RLS_SQL = """
-- 1. Secure membership-derived tenant context function (NO SECURITY DEFINER)
CREATE OR REPLACE FUNCTION set_tenant_context(p_user_id uuid, p_tenant_id uuid)
RETURNS boolean AS $$
DECLARE
    v_is_superadmin boolean := false;
    v_is_member boolean := false;
BEGIN
    IF p_user_id IS NULL THEN
        PERFORM set_config('app.current_tenant_id', '', false);
        PERFORM set_config('app.is_super_admin', 'false', false);
        PERFORM set_config('app.current_user_id', '', false);
        RETURN true;
    END IF;

    -- Query teamflow_users directly for superadmin privilege
    SELECT is_superadmin INTO v_is_superadmin
    FROM teamflow_users
    WHERE id = p_user_id AND is_active = true;

    IF v_is_superadmin IS TRUE THEN
        PERFORM set_config('app.current_user_id', p_user_id::text, false);
        PERFORM set_config('app.is_super_admin', 'true', false);
        IF p_tenant_id IS NOT NULL THEN
            PERFORM set_config('app.current_tenant_id', p_tenant_id::text, false);
        ELSE
            PERFORM set_config('app.current_tenant_id', '', false);
        END IF;
        RETURN true;
    END IF;

    -- Non-superadmin: If no tenant specified, establish user-only context so user can discover their memberships
    IF p_tenant_id IS NULL THEN
        IF EXISTS (SELECT 1 FROM teamflow_users WHERE id = p_user_id AND is_active = true) THEN
            PERFORM set_config('app.current_user_id', p_user_id::text, false);
            PERFORM set_config('app.current_tenant_id', '', false);
            PERFORM set_config('app.is_super_admin', 'false', false);
            RETURN true;
        ELSE
            PERFORM set_config('app.current_user_id', '', false);
            PERFORM set_config('app.current_tenant_id', '', false);
            PERFORM set_config('app.is_super_admin', 'false', false);
            RETURN false;
        END IF;
    END IF;

    -- Non-superadmin with requested organization: Validate active membership
    PERFORM set_config('app.current_tenant_id', p_tenant_id::text, false);
    PERFORM set_config('app.current_user_id', p_user_id::text, false);

    SELECT EXISTS (
        SELECT 1 
        FROM teamflow_memberships m
        JOIN teamflow_organizations o ON o.id = m.organization_id
        WHERE m.user_id = p_user_id 
          AND m.organization_id = p_tenant_id 
          AND m.is_active = true
          AND o.is_active = true
    ) INTO v_is_member;

    IF v_is_member IS TRUE THEN
        PERFORM set_config('app.current_user_id', p_user_id::text, false);
        PERFORM set_config('app.current_tenant_id', p_tenant_id::text, false);
        PERFORM set_config('app.is_super_admin', 'false', false);
        RETURN true;
    END IF;

    -- Unauthorized
    PERFORM set_config('app.current_user_id', '', false);
    PERFORM set_config('app.current_tenant_id', '', false);
    PERFORM set_config('app.is_super_admin', 'false', false);
    RETURN false;
END;
$$ LANGUAGE plpgsql;

-- 2. Clear tenant context function
CREATE OR REPLACE FUNCTION clear_tenant_context()
RETURNS void AS $$
BEGIN
    PERFORM set_config('app.current_tenant_id', '', false);
    PERFORM set_config('app.is_super_admin', 'false', false);
    PERFORM set_config('app.current_user_id', '', false);
END;
$$ LANGUAGE plpgsql;

-- 3. Functions for checking active tenant UUID, current user UUID & superadmin status safely
CREATE OR REPLACE FUNCTION current_tenant_uuid() RETURNS uuid AS $$
BEGIN
    RETURN NULLIF(current_setting('app.current_tenant_id', true), '')::uuid;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

CREATE OR REPLACE FUNCTION current_user_uuid() RETURNS uuid AS $$
BEGIN
    RETURN NULLIF(current_setting('app.current_user_id', true), '')::uuid;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

CREATE OR REPLACE FUNCTION is_platform_superadmin() RETURNS boolean AS $$
BEGIN
    RETURN COALESCE(current_setting('app.is_super_admin', true) = 'true', false);
EXCEPTION
    WHEN OTHERS THEN
        RETURN false;
END;
$$ LANGUAGE plpgsql STABLE;

DO $$
BEGIN
    IF EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'teamflow_app') THEN
        GRANT EXECUTE ON FUNCTION set_tenant_context(uuid, uuid) TO teamflow_app;
        GRANT EXECUTE ON FUNCTION clear_tenant_context() TO teamflow_app;
        GRANT EXECUTE ON FUNCTION current_tenant_uuid() TO teamflow_app;
        GRANT EXECUTE ON FUNCTION current_user_uuid() TO teamflow_app;
        GRANT EXECUTE ON FUNCTION is_platform_superadmin() TO teamflow_app;
        GRANT USAGE ON SCHEMA public TO teamflow_app;
        GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO teamflow_app;
        GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO teamflow_app;
    END IF;
    IF EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'teamflow_readonly') THEN
        GRANT EXECUTE ON FUNCTION current_tenant_uuid() TO teamflow_readonly;
        GRANT EXECUTE ON FUNCTION current_user_uuid() TO teamflow_readonly;
        GRANT EXECUTE ON FUNCTION is_platform_superadmin() TO teamflow_readonly;
        GRANT USAGE ON SCHEMA public TO teamflow_readonly;
        GRANT SELECT ON ALL TABLES IN SCHEMA public TO teamflow_readonly;
    END IF;
END $$;

-- 4. Enable RLS and create 4 distinct CRUD policies on all 13 tenant-owned tables
DO $$
DECLARE
    tbl TEXT;
    target_tables TEXT[] := ARRAY[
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
        'teamflow_memberships'
    ];
BEGIN
    FOREACH tbl IN ARRAY target_tables
    LOOP
        IF EXISTS (SELECT FROM pg_tables WHERE schemaname = 'public' AND tablename = tbl) THEN
            EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY;', tbl);
            EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY;', tbl);

            EXECUTE format('DROP POLICY IF EXISTS tenant_select_policy ON %I;', tbl);
            EXECUTE format('DROP POLICY IF EXISTS tenant_insert_policy ON %I;', tbl);
            EXECUTE format('DROP POLICY IF EXISTS tenant_update_policy ON %I;', tbl);
            EXECUTE format('DROP POLICY IF EXISTS tenant_delete_policy ON %I;', tbl);

            -- 3. SELECT Policy (memberships allows organization scope, superadmin, or own user scope)
            IF tbl = 'teamflow_memberships' THEN
                EXECUTE format(
                    'CREATE POLICY tenant_select_policy ON %I FOR SELECT ' ||
                    'USING (is_platform_superadmin() OR organization_id = current_tenant_uuid() OR user_id = current_user_uuid());',
                    tbl
                );
            ELSE
                EXECUTE format(
                    'CREATE POLICY tenant_select_policy ON %I FOR SELECT ' ||
                    'USING (is_platform_superadmin() OR organization_id = current_tenant_uuid());',
                    tbl
                );
            END IF;

            IF tbl = 'teamflow_memberships' THEN
                EXECUTE format(
                    'CREATE POLICY tenant_insert_policy ON %I FOR INSERT ' ||
                    'WITH CHECK (is_platform_superadmin() OR organization_id = current_tenant_uuid() OR user_id = current_user_uuid() OR current_tenant_uuid() IS NULL);',
                    tbl
                );
            ELSE
                EXECUTE format(
                    'CREATE POLICY tenant_insert_policy ON %I FOR INSERT ' ||
                    'WITH CHECK (is_platform_superadmin() OR organization_id = current_tenant_uuid());',
                    tbl
                );
            END IF;

            EXECUTE format(
                'CREATE POLICY tenant_update_policy ON %I FOR UPDATE ' ||
                'USING (is_platform_superadmin() OR organization_id = current_tenant_uuid()) ' ||
                'WITH CHECK (is_platform_superadmin() OR organization_id = current_tenant_uuid());',
                tbl
            );

            EXECUTE format(
                'CREATE POLICY tenant_delete_policy ON %I FOR DELETE ' ||
                'USING (is_platform_superadmin() OR organization_id = current_tenant_uuid());',
                tbl
            );
        END IF;
    END LOOP;
END $$;
"""

REVERSE_SQL = """
DO $$
DECLARE
    tbl TEXT;
    target_tables TEXT[] := ARRAY[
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
        'teamflow_memberships'
    ];
BEGIN
    FOREACH tbl IN ARRAY target_tables
    LOOP
        IF EXISTS (SELECT FROM pg_tables WHERE schemaname = 'public' AND tablename = tbl) THEN
            EXECUTE format('DROP POLICY IF EXISTS tenant_select_policy ON %I;', tbl);
            EXECUTE format('DROP POLICY IF EXISTS tenant_insert_policy ON %I;', tbl);
            EXECUTE format('DROP POLICY IF EXISTS tenant_update_policy ON %I;', tbl);
            EXECUTE format('DROP POLICY IF EXISTS tenant_delete_policy ON %I;', tbl);
            EXECUTE format('ALTER TABLE %I DISABLE ROW LEVEL SECURITY;', tbl);
        END IF;
    END LOOP;
END $$;

DROP FUNCTION IF EXISTS set_tenant_context(uuid, uuid);
DROP FUNCTION IF EXISTS clear_tenant_context();
DROP FUNCTION IF EXISTS current_tenant_uuid();
DROP FUNCTION IF EXISTS current_user_uuid();
DROP FUNCTION IF EXISTS is_platform_superadmin();
"""

class Migration(migrations.Migration):
    dependencies = [
        ('organizations', '0001_initial'),
        ('accounts', '0001_initial'),
        ('memberships', '0001_initial'),
        ('projects', '0001_initial'),
        ('tasks', '0001_initial'),
        ('subscriptions', '0001_initial'),
        ('usage', '0001_initial'),
        ('billing', '0001_initial'),
        ('notifications', '0001_initial'),
        ('audit', '0001_initial'),
    ]

    operations = [
        migrations.RunSQL(sql=RLS_SQL, reverse_sql=REVERSE_SQL),
    ]
