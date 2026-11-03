# TEAMFLOW REST API Specification

All protected endpoints require a valid JWT Bearer token:
`Authorization: Bearer <access_token>`

Tenant-scoped endpoints accept an optional header to switch organization context:
`X-Organization-ID: <organization_uuid>`

## 1. Authentication (`/api/auth/`)
- `POST /api/auth/register/`: Register a new user and initialize an organization workspace.
- `POST /api/auth/login/`: Obtain JWT access token, refresh token, and user organization list.
- `POST /api/auth/refresh/`: Rotate expired access token using refresh token.
- `POST /api/auth/logout/`: Invalidate and blacklist active refresh token.
- `GET /api/auth/profile/`: Fetch currently authenticated user profile.
- `PATCH /api/auth/profile/`: Update user profile (name, phone number).
- `POST /api/auth/password-reset/`: Request password reset instructions.

## 2. Organizations & Workspaces (`/api/organizations/`)
- `GET /api/organizations/`: List user organizations (or all organizations for Super Admin).
- `GET /api/organizations/current/`: Retrieve details and quotas of active organization.
- `PATCH /api/organizations/current/`: Update organization name, website (Owner only).
- `POST /api/organizations/{id}/toggle_status/`: Suspend or activate organization (Super Admin only).

## 3. Team & Memberships (`/api/members/`)
- `GET /api/members/`: List members in active organization.
- `POST /api/members/invite/`: Invite a new employee with assigned role (Admin/Owner only).
- `PATCH /api/members/{id}/`: Update member role.
- `DELETE /api/members/{id}/`: Remove member from workspace.
- `GET /api/members/roles/`: List selectable workspace roles.

## 4. Projects & Tasks (`/api/projects/` & `/api/tasks/`)
- `GET /api/projects/`: List projects with progress calculations.
- `POST /api/projects/`: Create a new project.
- `GET /api/projects/{id}/`: Retrieve project details and task count.
- `PATCH /api/projects/{id}/`: Update project status, priority, or dates.
- `DELETE /api/projects/{id}/`: Delete project (Admin/Owner only).
- `GET /api/tasks/`: List tasks with filters (project, status, priority, assignee).
- `POST /api/tasks/`: Create a task.
- `POST /api/tasks/{id}/change_status/`: Advance task status on Kanban board.
- `POST /api/tasks/{id}/add_comment/`: Add a collaboration comment to a task.
- `GET /api/tasks/kanban_board/`: Fetch structured columns (TODO, IN_PROGRESS, IN_REVIEW, DONE).

## 5. Subscriptions & Billing (`/api/subscriptions/` & `/api/billing/`)
- `GET /api/subscriptions/plans/`: List available subscription plans.
- `GET /api/subscriptions/current/`: Fetch active subscription details and period end.
- `POST /api/subscriptions/cancel/`: Schedule subscription cancellation at period end.
- `GET /api/billing/invoices/`: List organization invoices.
- `GET /api/billing/invoices/{id}/download/`: Download ReportLab-generated PDF invoice.
- `GET /api/billing/invoices/export/csv/`: Download invoice history in CSV format.
- `POST /api/billing/checkout/`: Create Stripe Checkout Session.
- `POST /api/billing/dev-upgrade/`: Instant development mode plan upgrade.
- `POST /api/webhooks/stripe/`: Stripe webhook receiver verifying signatures and enforcing idempotency.

## 6. Usage & Metering (`/api/usage/`)
- `GET /api/usage/counters/`: Get current active quota utilization.
- `GET /api/usage/records/`: Retrieve raw metered invocation logs.
- `GET /api/usage/analytics/`: 30-day aggregated daily request trends for Recharts graphs.

## 7. Audit & Telemetry (`/api/audit/`)
- `GET /api/audit/`: List organization mutating API audit logs.
