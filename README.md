# TeamFlow

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.0-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

**Live Deployment:** [https://teamflow-seven-rho.vercel.app/](https://teamflow-seven-rho.vercel.app/) *(repository homepage metadata; not live-probed during this audit)*

TeamFlow is a multi-tenant B2B SaaS project and task management platform built with Django 5, Django REST Framework, PostgreSQL 16, Celery, Redis, and React 18. It combines application-layer RBAC and tenant scoping with PostgreSQL Row-Level Security (RLS) policies, atomic usage-quota metering, Stripe subscription billing, asynchronous background tasks, and PDF/CSV reporting.

---

## Key Features

- **Multi-Tenant Organization Isolation**
  - Dedicated PostgreSQL roles (`teamflow_owner`, `teamflow_app` with `NOSUPERUSER` and `NOBYPASSRLS`, and `teamflow_readonly`) defined in `infrastructure/database/01_init_db.sql`.
  - `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY` with four CRUD policies (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) across 13 tenant-owned tables (`infrastructure/database/02_enable_rls.sql`, `backend/apps/organizations/migrations/0002_enable_rls.py`).
  - Invoker-privilege SQL function `set_tenant_context(p_user_id, p_tenant_id)` that verifies active membership directly against database tables before setting tenant context.
  - Application-layer `TenantContextMiddleware`, `contextvars`-backed `tenant_context()`, `TenantManager`, and `TenantModel` checks.
- **Authentication and RBAC**
  - JWT authentication via `djangorestframework-simplejwt` with refresh-token rotation and blacklisting.
  - Role hierarchy enforced via custom DRF permissions: `IsSuperAdmin`, `IsTenantMember`, `IsTenantAdmin`, and `IsTenantOwner`.
- **Workspace Modules**
  - Projects, Kanban-style tasks and comments, team memberships and invitations, notifications, and audit logs across 10 Django apps (`accounts`, `organizations`, `memberships`, `projects`, `tasks`, `subscriptions`, `billing`, `usage`, `notifications`, `audit`).
- **Concurrency-Safe Usage Metering**
  - `apps/usage/services/metering.py` uses `transaction.atomic()` and `select_for_update()` row locking backed by a database `CheckConstraint(current_value <= max_limit)`.
- **Advanced SQL Analytics**
  - `apps/organizations/services/advanced_analytics.py` runs raw PostgreSQL CTEs, a 7-day rolling window (`AVG() OVER`), `ROW_NUMBER()`, and `DENSE_RANK()` exposed via the organization viewset.
- **Billing, Invoices, and Webhooks**
  - Stripe Checkout integration (`apps/billing/services/stripe_service.py`) with HMAC webhook verification (`stripe.Webhook.construct_event`) and idempotency tracking via `WebhookEvent.stripe_event_id`.
  - Invoice PDF generation via ReportLab and CSV export endpoints.
- **Asynchronous Tasks (Docker/Celery Stack)**
  - Seven `@shared_task` jobs (monthly invoice generation, payment reminders, invoice PDF task, CSV usage export, subscription expiry checks, daily usage aggregation, and quota alerts) with five Celery Beat schedules.
- **React 18 SPA & OpenAPI Docs**
  - Public, workspace, and platform-admin dashboards wired via Axios with automatic JWT refresh rotation and `X-Organization-ID` header propagation.
  - Auto-generated OpenAPI schema at `/api/schema/`, Swagger UI at `/api/docs/`, and ReDoc at `/api/redoc/`.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend API | Python 3.11, Django 5.0, Django REST Framework 3.14+, `djangorestframework-simplejwt`, `django-cors-headers`, `django-filter`, `drf-spectacular`, Gunicorn, WhiteNoise |
| Database & Cache | PostgreSQL 16 (`psycopg2-binary`), Redis 7 |
| Background Processing | Celery 5.3+ with Celery Beat |
| Billing & Exports | Stripe SDK 8+, ReportLab 4+ |
| Frontend | React 18.2, React Router DOM 6.22, Axios, Recharts, Lucide React, Tailwind CSS 3.4, Vite 5.1 |
| Infrastructure & Deploy | Docker, Docker Compose (dev & prod), Nginx, Render (`render.yaml`), Vercel (`vercel.json`) |
| Testing | `pytest` 8+, `pytest-django` 4.8+ |

---

## System Architecture

```mermaid
flowchart LR
    Browser["React 18 SPA (Vite / Vercel / Nginx)"]
    API["Django 5 + DRF API (Gunicorn)"]
    MW["Middleware: TenantContext, Audit, RateLimit"]
    PG[("PostgreSQL 16 (Multi-Role + 13-Table FORCE RLS)")]
    Redis[("Redis 7 Broker/Backend")]
    Worker["Celery Worker & Beat"]
    Stripe["Stripe API & Webhooks"]

    Browser -->|JWT + X-Organization-ID| API
    API --> MW
    MW --> PG
    API -->|Enqueue Tasks| Redis
    Redis --> Worker
    Worker --> PG
    API -->|Checkout Sessions| Stripe
    Stripe -->|Signed Webhook Events| API
```

---

## Project Structure

```text
TeamFlow/
├── backend/
│   ├── apps/
│   │   ├── accounts/          # Auth, profiles, seed_demo_data command
│   │   ├── audit/             # Audit logs
│   │   ├── billing/           # Invoices, payments, Stripe service & webhooks, PDF export
│   │   ├── common/            # Shared models, pagination, permissions, exceptions
│   │   ├── memberships/       # Org memberships & invitations
│   │   ├── notifications/     # User notifications
│   │   ├── organizations/     # Tenants, RLS migration, advanced SQL analytics
│   │   ├── projects/          # Projects CRUD
│   │   ├── subscriptions/     # Plans & active subscriptions
│   │   ├── tasks/             # Tasks & comments CRUD
│   │   └── usage/             # Atomic usage counters & metering
│   ├── config/                # settings, urls, celery, wsgi, asgi
│   ├── middleware/            # tenant_middleware, tenant_context, audit, rate_limit
│   ├── tests/                 # 8 pytest modules (28 tests)
│   ├── Dockerfile
│   ├── Procfile
│   ├── entrypoint.sh
│   ├── start.sh
│   ├── manage.py
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── context/           # AuthContext
│   │   ├── layouts/           # Public, workspace, admin layouts
│   │   ├── pages/             # Dashboard, Projects, Tasks, Team, Usage, Billing, Admin
│   │   ├── routes/            # AppRoutes.jsx
│   │   └── services/          # api.js (Axios + token refresh)
│   ├── Dockerfile
│   ├── Dockerfile.prod
│   ├── nginx.conf
│   ├── vercel.json
│   └── package.json
├── infrastructure/
│   ├── database/              # 01_init_db.sql, 02_enable_rls.sql
│   └── nginx/                 # nginx.conf
├── docs/                      # Architecture, API, DB design, security, VPS deployment
├── scripts/                   # run_local.sh, seed.sh, test.sh, deploy_vps.sh
├── .env.example
├── .env.prod.example
├── docker-compose.yml
├── docker-compose.prod.yml
├── render.yaml
├── vercel.json
└── LICENSE
```

---

## API Endpoint Groups

| Prefix | Purpose |
|---|---|
| `/health/` | Health check endpoint |
| `/api/schema/`, `/api/docs/`, `/api/redoc/` | OpenAPI schema and interactive documentation |
| `/api/auth/` | Registration, JWT login/refresh/logout, profile, password reset stub |
| `/api/organizations/` | Organization CRUD, `current`, `advanced_analytics`, `platform_metrics`, `toggle_status` |
| `/api/members/` | Member management, invitations, roles |
| `/api/projects/` | Project CRUD |
| `/api/tasks/` | Task and Kanban workflow CRUD |
| `/api/subscriptions/` | Subscription plans, current subscription, cancellation |
| `/api/billing/` | Invoices, PDF download, CSV export, payments, Stripe checkout, `dev-upgrade` |
| `/api/usage/` | Usage counters, records, analytics |
| `/api/notifications/` | Notification listing and read actions |
| `/api/audit/` | Audit log queries |
| `/api/webhooks/stripe/` | Stripe webhook receiver |

---

## Prerequisites

- **Recommended:** Docker and Docker Compose
- **Manual local setup:** Python 3.11, PostgreSQL 16, Redis 7, Node.js 18+

---

## Installation and Setup

### Docker Compose (Recommended)

```bash
git clone https://github.com/tarunkartikeya/TeamFlow.git
cd TeamFlow
cp .env.example .env
docker compose up --build
```

Default endpoints (from `docker-compose.yml`):

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/api/docs/`
- Health Check: `http://localhost:8000/health/`

To run the test suite inside Docker:

```bash
docker compose exec backend pytest -v
```

*(Note: Docker Compose execution was not run during the Windows audit because the local Docker daemon was not running.)*

### Cloud Deployment Configuration

- `render.yaml` configures the Django web service on Render using `DATABASE_URL` (supporting Supabase PostgreSQL SSL) and WhiteNoise static file serving.
- `vercel.json` and `frontend/vercel.json` configure the React/Vite frontend deployment on Vercel.
- On the Render free-tier blueprint, `CELERY_TASK_ALWAYS_EAGER` is set to `"True"` and no Redis/Celery worker service is provisioned, so background tasks execute synchronously inside the web process.

---

## Environment Variables

Copy `.env.example` to `.env` and populate values locally (never commit `.env`):

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django secret key (use a strong random value) |
| `DEBUG` | `True` for local development, `False` for production |
| `ALLOWED_HOSTS` | Comma-separated allowed hostnames |
| `DATABASE_URL` | Optional full Postgres connection URI (used in cloud deploys) |
| `DB_ENGINE`, `DB_NAME`, `DB_HOST`, `DB_PORT` | Database connection parameters |
| `DB_USER`, `DB_PASSWORD` | Application role (`teamflow_app`) credentials |
| `MIGRATION_DB_USER`, `MIGRATION_DB_PASSWORD` | Schema owner role (`teamflow_owner`) credentials |
| `READONLY_DB_USER`, `READONLY_DB_PASSWORD` | Read-only role (`teamflow_readonly`) credentials |
| `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | Redis connection URLs for Celery |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | JWT lifetime configuration |
| `STRIPE_PUBLIC_KEY`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_ENABLED` | Stripe billing integration (placeholder `sk_test_sample*` activates dev mock mode) |
| `VITE_API_URL` | Frontend API base URL |

---

## Testing and Validation

The repository includes **28 `pytest` tests** across 8 modules in `backend/tests/`:

| Test File | Tests | Scope |
|---|---:|---|
| `test_authentication.py` | 4 | Registration, valid/invalid login, unauthenticated rejection |
| `test_celery_tasks.py` | 4 | Daily usage aggregation, monthly invoice, quota alert, payment reminder |
| `test_concurrency_billing.py` | 2 | Sequential quota enforcement, 10-thread simultaneous race for 1 slot |
| `test_modules_crud.py` | 5 | Projects, tasks/Kanban, invites, subscriptions/PDF download, notifications |
| `test_multi_tenancy.py` | 6 | Cross-tenant CRUD isolation across 3 tenants, raw SQL context, leakage checks |
| `test_rbac.py` | 3 | Member/admin/owner permission checks |
| `test_rls_inventory.py` | 3 | `TenantModel` coverage, `pg_tables`/`pg_policies` CRUD checks, privilege-escalation prevention |
| `test_stripe_webhooks.py` | 1 | Duplicate webhook event idempotency |

**Audit execution note:** `pytest` tests were **not executed** during this audit because Docker Desktop daemon and local PostgreSQL/Django dependencies were unavailable in the audit environment. Tests were verified by static inspection only.

---

## Known Limitations and Security Notes

Based on source-code inspection, the following issues should be addressed before using this codebase in production:

1. **Unguarded mock upgrade endpoint:** `backend/apps/billing/views.py` exposes `dev_mock_upgrade` (`/api/billing/dev-upgrade/`) without checking `settings.DEBUG`, allowing a tenant owner to simulate an upgrade regardless of environment.
2. **RLS `set_config` scope mismatch:** Comments and docs describe transaction-local tenant context (`is_local = true`), but `infrastructure/database/02_enable_rls.sql` and `backend/apps/organizations/migrations/0002_enable_rls.py` pass `false` (session-scoped). Context isolation currently depends on middleware cleanup in `process_response` / `process_exception`.
3. **Permissive defaults:** `backend/config/settings.py` contains a fallback `SECRET_KEY`, defaults `ALLOWED_HOSTS` to `['*']`, and enables `CORS_ALLOW_ALL_ORIGINS = True` alongside `CORS_ALLOW_CREDENTIALS = True`. `render.yaml` also sets `ALLOWED_HOSTS: "*"`.
4. **Init SQL role defaults:** `infrastructure/database/01_init_db.sql` defines default local role passwords and grants `CREATEDB` to `teamflow_app`.
5. **Membership RLS insert policy:** `teamflow_memberships` allows `INSERT` when `current_tenant_uuid() IS NULL`.
6. **Per-process rate limiting:** No Redis `CACHES` backend is configured in `settings.py`, so `APIRateLimitMiddleware` falls back to Django's in-memory `LocMemCache`.
7. **Stubbed password reset:** `PasswordResetRequestView` (`backend/apps/accounts/views.py`) returns HTTP 200 without sending email.
8. **Tracked runtime artifact:** `backend/celerybeat-schedule` is committed in git and should be untracked and ignored.

---

## Future Improvements

- Gate or remove `/api/billing/dev-upgrade/` in non-debug environments.
- Switch all `set_config(..., false)` calls in RLS functions to `true` (transaction-local) and test under connection pooling (e.g., PgBouncer).
- Configure Redis-backed `CACHES` for distributed rate limiting, tighten CORS/ALLOWED_HOSTS defaults, and remove `backend/celerybeat-schedule` from version control.
- Provision Redis and Celery workers for cloud deployments instead of running eager tasks.
- Integrate transactional email for password resets and invitations.
- Add GitHub Actions CI running `pytest` against PostgreSQL 16 and introduce frontend automated tests.

---

## Contributors

Per repository commit history:

- **vinay12reddy** — Core application codebase (Django multi-tenant architecture, PostgreSQL RLS schema and migrations, Celery tasks, Stripe billing, React 18 frontend, Docker Compose/Nginx configs, test suite, and documentation).
- **Bhavana Tarun Bala Anjani Kartikeya (`tarunkartikeya` / `klu-2500030890`)** — Cloud deployment configuration and adaptations (`render.yaml`, `vercel.json`, `backend/Procfile`, `backend/start.sh`, `backend/entrypoint.sh`, `DATABASE_URL` SSL parsing and WhiteNoise static storage in `settings.py`, and conditional role grants in `0002_enable_rls.py` for managed PostgreSQL/Supabase).

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
