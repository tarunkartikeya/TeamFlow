# TEAMFLOW V2 Architecture Specification

## 1. Multi-Role PostgreSQL Security Model

To prevent privileged database users from bypassing security policies, TEAMFLOW V2 decouples database operations into three specialized roles:

```
┌─────────────────────────────────────────────────────────────┐
│                    PostgreSQL 16 Engine                     │
├──────────────────────────────┬──────────────────────────────┤
│ teamflow_owner (Schema Owner)│ - Owns all tables & schema   │
│                              │ - Executes migrations        │
├──────────────────────────────┼──────────────────────────────┤
│ teamflow_app (Runtime Role)  │ - NOSUPERUSER, NOBYPASSRLS   │
│                              │ - Subject to FORCE RLS       │
│                              │ - Runs normal API queries    │
├──────────────────────────────┼──────────────────────────────┤
│ teamflow_readonly (Reports)  │ - SELECT only, NOBYPASSRLS   │
│                              │ - Subject to FORCE RLS       │
└──────────────────────────────┴──────────────────────────────┘
```

## 2. Transaction-Local Row-Level Security Architecture

```
HTTP Request with JWT / X-Organization-ID
                │
                ▼
  [Django TenantContextMiddleware]
  1. Validates user membership in tenant
  2. Sets contextvars: current_tenant_id
  3. Executes inside active transaction (ATOMIC_REQUESTS=True):
     SELECT set_tenant_context('...', is_superadmin);
                │
                ▼
  [PostgreSQL Kernel Execution]
  - set_config('app.current_tenant_id', id, true) [is_local=true]
  - Restrictive policies filter SELECT, INSERT, UPDATE, DELETE
                │
                ▼
  [HTTP Response / Exception Exit]
  1. Transaction commits or rolls back
  2. PostgreSQL automatically clears transaction-local settings
  3. Middleware executes SELECT clear_tenant_context() as safeguard
```

## 3. Concurrency Quota Control Engine
API request metering uses pessimistic locking combined with check constraints:
- `select_for_update()` locks the counter row.
- Python evaluates `counter.current_value + amount > counter.max_limit`.
- Database constraint `check_quota_not_exceeded` guarantees no overrun is physically permitted.
