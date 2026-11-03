# TEAMFLOW V3 Enterprise Security Specification

## 1. PostgreSQL RLS Security Architecture (V3 Hardening)

In TEAMFLOW V3, the database-level tenant isolation was fundamentally redesigned to eliminate client privilege escalation vulnerabilities:

### Critical Security Fixes Applied in V3:
1. **Elimination of Insecure `SECURITY DEFINER`**:
   - In earlier iterations, `set_tenant_context()` ran with the elevated permissions of the database owner (`SECURITY DEFINER`).
   - In V3, `set_tenant_context()` runs with standard invoker security (`teamflow_app`), adhering strictly to principle-of-least-privilege without bypassing database boundaries.

2. **Server-Side Membership Derivation**:
   - The PostgreSQL function no longer accepts arbitrary boolean parameters like `p_is_superadmin`.
   - Instead, the function signature is strictly:
     ```sql
     CREATE OR REPLACE FUNCTION set_tenant_context(p_user_id uuid, p_tenant_id uuid)
     RETURNS boolean
     ```
   - Inside PostgreSQL, the function independently validates:
     - **Superadmin Check**: Queries `teamflow_users` directly for `is_superadmin = true AND is_active = true`.
     - **Tenant Membership Check**: Queries `teamflow_memberships` and `teamflow_organizations` to confirm that `p_user_id` is an active member of `p_tenant_id`.
     - **Unauthorized Requests**: If the user is not an active member of the requested tenant, context variables are immediately reset to empty and the function returns `false`.

3. **Complete 13-Table RLS Inventory**:
   - All 13 tenant-owned database tables are protected by kernel Row-Level Security:
     1. `teamflow_subscriptions`
     2. `teamflow_projects`
     3. `teamflow_tasks`
     4. `teamflow_task_comments`
     5. `teamflow_invoices`
     6. `teamflow_invoice_items`
     7. `teamflow_payments`
     8. `teamflow_usage_counters`
     9. `teamflow_usage_records`
     10. `teamflow_notifications`
     11. `teamflow_audit_logs`
     12. `teamflow_invitations`
     13. `teamflow_memberships`
   - Every table enforces `FORCE ROW LEVEL SECURITY` and 4 distinct restrictive CRUD policies:
     - `tenant_select_policy`
     - `tenant_insert_policy`
     - `tenant_update_policy`
     - `tenant_delete_policy`

---

## 2. Transaction Management & Middleware Security

```
1. Incoming HTTP Request with JWT & X-Organization-ID
                │
                ▼
  [TenantContextMiddleware: process_request]
  - Decodes and authenticates JWT.
  - Pre-validates user membership against target tenant.
  - Returns HTTP 403 Forbidden on unauthorized switching.
                │
                ▼
  [Django Core Transaction Initialization]
  - ATOMIC_REQUESTS = True begins a database transaction block.
                │
                ▼
  [TenantContextMiddleware: process_view]
  - Executes: SELECT set_tenant_context(user.id, tenant.id);
  - Sets transaction-local settings: set_config('app.current_tenant_id', id, true).
  - is_local=true ensures context is automatically cleared upon transaction commit or rollback.
                │
                ▼
  [View & Model Operations]
  - TenantManager filters querysets.
  - PostgreSQL RLS kernel blocks unauthorized records.
  - TenantModel.save() rejects cross-tenant object manipulation.
                │
                ▼
  [process_response / process_exception]
  - Executes: SELECT clear_tenant_context();
  - Clears thread-safe contextvars.
  - Connection returned clean to connection pool.
```

---

## 3. Automated Policy Inventory Testing

TEAMFLOW V3 includes an automated test `tests/test_rls_inventory.py` that:
- Inspects all Django models in the runtime.
- Catalogs every table with an `organization` foreign key or inheriting from `TenantModel`.
- Queries `pg_tables` and `pg_policies` to verify that `rowsecurity = true` and all 4 policies exist for every tenant table.
- Simulates privilege escalation attempts to prove that non-superadmin users cannot gain elevated access.
