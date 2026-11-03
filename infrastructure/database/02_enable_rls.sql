-- ============================================================================
-- TEAMFLOW V3: PostgreSQL Kernel Row-Level Security (RLS) Configuration
-- Secure membership-derived tenant context (NO SECURITY DEFINER)
-- Restrictive tenant isolation policies across all 13 tenant-owned tables
-- ============================================================================

-- Function to establish tenant context derived strictly from authenticated user membership
-- Does NOT use SECURITY DEFINER to prevent privilege escalation.
CREATE OR REPLACE FUNCTION set_tenant_context(p_user_id uuid, p_tenant_id uuid)
RETURNS boolean AS $$
DECLARE
    v_is_superadmin boolean := false;
    v_is_member boolean := false;
BEGIN
    -- 1. Unauthenticated request: Clear context and return true
    IF p_user_id IS NULL THEN
        PERFORM set_config('app.current_tenant_id', '', false);
        PERFORM set_config('app.is_super_admin', 'false', false);
        PERFORM set_config('app.current_user_id', '', false);
        RETURN true;
    END IF;

    -- 2. Validate superadmin status directly from teamflow_users table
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

    -- 3. Non-superadmin: If no tenant specified, establish user-only context so user can discover their memberships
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

    -- 4. Non-superadmin with requested organization: Validate active membership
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

    -- 5. Not authorized: Reset all context variables to empty/false
    PERFORM set_config('app.current_user_id', '', false);
    PERFORM set_config('app.current_tenant_id', '', false);
    PERFORM set_config('app.is_super_admin', 'false', false);
    RETURN false;
END;
$$ LANGUAGE plpgsql;

-- Stored procedure to safely clear tenant context
CREATE OR REPLACE FUNCTION clear_tenant_context()
RETURNS void AS $$
BEGIN
    PERFORM set_config('app.current_tenant_id', '', false);
    PERFORM set_config('app.is_super_admin', 'false', false);
    PERFORM set_config('app.current_user_id', '', false);
END;
$$ LANGUAGE plpgsql;

-- Helper function to inspect current tenant context safely
CREATE OR REPLACE FUNCTION current_tenant_uuid() RETURNS uuid AS $$
BEGIN
    RETURN NULLIF(current_setting('app.current_tenant_id', true), '')::uuid;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

-- Helper function to inspect current authenticated user safely
CREATE OR REPLACE FUNCTION current_user_uuid() RETURNS uuid AS $$
BEGIN
    RETURN NULLIF(current_setting('app.current_user_id', true), '')::uuid;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

-- Helper function to inspect current superadmin status safely
CREATE OR REPLACE FUNCTION is_platform_superadmin() RETURNS boolean AS $$
BEGIN
    RETURN COALESCE(current_setting('app.is_super_admin', true) = 'true', false);
EXCEPTION
    WHEN OTHERS THEN
        RETURN false;
END;
$$ LANGUAGE plpgsql STABLE;

-- Grant execution to application and reporting roles
GRANT EXECUTE ON FUNCTION set_tenant_context(uuid, uuid) TO teamflow_app;
GRANT EXECUTE ON FUNCTION clear_tenant_context() TO teamflow_app;
GRANT EXECUTE ON FUNCTION current_tenant_uuid() TO teamflow_app, teamflow_readonly;
GRANT EXECUTE ON FUNCTION current_user_uuid() TO teamflow_app, teamflow_readonly;
GRANT EXECUTE ON FUNCTION is_platform_superadmin() TO teamflow_app, teamflow_readonly;

-- Grant table and sequence privileges
GRANT USAGE ON SCHEMA public TO teamflow_app, teamflow_readonly;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO teamflow_app;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO teamflow_readonly;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO teamflow_app;

-- Complete inventory of all 13 tenant-owned tables requiring Row-Level Security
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
            -- 1. Enable RLS and Force RLS so all roles adhere to policies
            EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY;', tbl);
            EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY;', tbl);

            -- 2. Drop existing policies to ensure clean idempotent state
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

            -- 4. INSERT Policy (WITH CHECK enforces tenant boundary on row creation)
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

            -- 5. UPDATE Policy (USING filters target rows, WITH CHECK prevents transferring to other tenant)
            EXECUTE format(
                'CREATE POLICY tenant_update_policy ON %I FOR UPDATE ' ||
                'USING (is_platform_superadmin() OR organization_id = current_tenant_uuid()) ' ||
                'WITH CHECK (is_platform_superadmin() OR organization_id = current_tenant_uuid());',
                tbl
            );

            -- 6. DELETE Policy
            EXECUTE format(
                'CREATE POLICY tenant_delete_policy ON %I FOR DELETE ' ||
                'USING (is_platform_superadmin() OR organization_id = current_tenant_uuid());',
                tbl
            );

            RAISE NOTICE 'Strict RLS (SELECT/INSERT/UPDATE/DELETE) active on: %', tbl;
        END IF;
    END LOOP;
END $$;
