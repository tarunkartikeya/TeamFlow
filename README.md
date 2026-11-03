# TEAMFLOW V3 — Hardened Enterprise Multi-Tenant B2B SaaS Platform

TEAMFLOW V3 is the fully upgraded, security-hardened release of the TEAMFLOW SaaS platform. It features **PostgreSQL Row-Level Security (RLS)** with membership-derived authorization, **Multi-Role Database Security**, **Atomic Concurrency Metering**, and a **React 18** SPA dashboard.

---

## 🛡️ Major Security & Engineering Enhancements in V3

1. **Elimination of Insecure `SECURITY DEFINER` RLS Functions**:
   - In earlier versions, `set_tenant_context` ran with elevated owner privileges and accepted arbitrary client-supplied flags (`p_is_superadmin`).
   - In V3, `set_tenant_context(p_user_id, p_tenant_id)` runs with standard invoker privileges (`teamflow_app`), querying `teamflow_users` and `teamflow_memberships` directly in the database to derive permissions.
   - Arbitrary tenant context claims or unverified frontend headers are strictly rejected by the database.

2. **Complete 13-Table RLS Coverage (Including Subscriptions)**:
   - Added kernel RLS policies to `teamflow_subscriptions`, resolving the previous policy gap.
   - All 13 tenant-owned tables (`teamflow_subscriptions`, `teamflow_projects`, `teamflow_tasks`, `teamflow_task_comments`, `teamflow_invoices`, `teamflow_invoice_items`, `teamflow_payments`, `teamflow_usage_counters`, `teamflow_usage_records`, `teamflow_notifications`, `teamflow_audit_logs`, `teamflow_invitations`, `teamflow_memberships`) enforce `FORCE ROW LEVEL SECURITY` and 4 distinct CRUD policies (SELECT, INSERT, UPDATE, DELETE).

3. **Transaction-Managed Middleware Hook (`process_view`)**:
   - `TenantContextMiddleware` establishes tenant context inside `process_view`—guaranteeing it executes within the transaction block established by `ATOMIC_REQUESTS = True`.
   - Settings are marked `is_local=true`, ensuring automatic cleanup upon transaction commit or rollback, and eliminating connection-pool leakage.

4. **Automated RLS Policy Inventory Test (`tests/test_rls_inventory.py`)**:
   - Automatically cross-references all models subclassing `TenantModel` against PostgreSQL's `pg_tables` and `pg_policies`.
   - Automatically fails the build if any new tenant table is missing RLS protection.

5. **Secrets & Environment Sanitization**:
   - Committed `.env` files containing raw passwords removed from the repository.
   - Comprehensive `.env.example` provided.
   - Docker Compose uses environment variable interpolation with safe development defaults.

6. **10-Thread Concurrency Quota Competition Test**:
   - Added automated multi-threaded tests verifying that when an organization has 1 API request remaining, 10 simultaneous requests result in exactly 1 success and 9 rejections.

---

## 🛠️ Technology Stack

| Component | Technology |
| :--- | :--- |
| **Frontend** | React 18, Tailwind CSS, React Router v6, Axios, Recharts, Lucide React, Vite |
| **Backend** | Python 3.11, Django 5, Django REST Framework, Simple JWT, ReportLab |
| **Database** | PostgreSQL 16 (Multi-Role Security, RLS Kernel Policies, Composite Indexes, Check Constraints) |
| **Background Processing** | Celery 5.3, Celery Beat, Redis 7 |
| **Payments** | Stripe API, Stripe Webhooks, Idempotent Database Event Logs |
| **DevOps** | Docker, Docker Compose (Development & Production configurations) |

---

## ⚡ Quickstart: Running TEAMFLOW V3

### Using Docker Compose (Recommended):
Make sure Docker Desktop is running, then run:

```bash
docker compose up --build
```

*This automatically boots PostgreSQL 16, Redis 7, the Django backend, Celery Worker, Celery Beat, and the React frontend.*

### Local Application URLs:
- **Frontend Dashboard**: [http://localhost:3000](http://localhost:3000)
- **Backend API & Health**: [http://localhost:8000/health/](http://localhost:8000/health/)
- **Interactive Swagger Docs**: [http://localhost:8000/api/docs/](http://localhost:8000/api/docs/)
- **Django Admin**: [http://localhost:8000/admin/](http://localhost:8000/admin/)

---

## 🔑 Demo Login Credentials

All pre-seeded demo accounts use password: `Password123!`

| Role | Email | Password | Access Scope |
| :--- | :--- | :--- | :--- |
| **Platform Super Admin** | `superadmin@teamflow.io` | `Password123!` | Global platform control plane (`/admin/platform`), MRR metrics, all tenants |
| **Organization Owner** | `owner@acme.com` | `Password123!` | Acme Technologies workspace, billing, Stripe checkout, organization settings |
| **Organization Admin** | `admin@acme.com` | `Password123!` | Acme Technologies project creation, Kanban task updates, employee invites |
| **Team Member** | `member@acme.com` | `Password123!` | Acme Technologies assigned tasks, Kanban board, personal profile |
| **Secondary Owner** | `owner@novasolutions.com` | `Password123!` | Nova Solutions sibling tenant (demonstrating multi-tenant isolation) |

---

## 🧪 Running Automated Tests

Run the full pytest suite inside the backend container:

```bash
docker compose exec backend pytest -v
```

Or locally without Docker:
```bash
cd backend && pytest -v
```

---

## 📄 License
This project is licensed under the MIT License.
