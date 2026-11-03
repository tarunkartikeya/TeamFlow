# TEAMFLOW Database Design & Entity Relationship Specification

## 1. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ MEMBERSHIPS : has
    USERS ||--o{ MEMBERSHIPS : belongs_to
    ROLES ||--o{ MEMBERSHIPS : defines
    ORGANIZATIONS ||--o{ SUBSCRIPTIONS : holds
    SUBSCRIPTION_PLANS ||--o{ SUBSCRIPTIONS : dictates
    ORGANIZATIONS ||--o{ PROJECTS : owns
    PROJECTS ||--o{ TASKS : contains
    USERS ||--o{ TASKS : assigned_to
    TASKS ||--o{ TASK_COMMENTS : has
    ORGANIZATIONS ||--o{ INVOICES : billed
    INVOICES ||--o{ INVOICE_ITEMS : includes
    INVOICES ||--o{ PAYMENTS : settles
    ORGANIZATIONS ||--o{ USAGE_COUNTERS : tracks
    ORGANIZATIONS ||--o{ USAGE_RECORDS : logs
    ORGANIZATIONS ||--o{ AUDIT_LOGS : records
    ORGANIZATIONS ||--o{ NOTIFICATIONS : receives
    ORGANIZATIONS ||--o{ INVITATIONS : issues

    ORGANIZATIONS {
        uuid id PK
        varchar name
        varchar slug UK
        boolean is_active
        int max_members
        int max_api_requests_per_month
        int storage_limit_gb
        timestamp created_at
    }

    USERS {
        uuid id PK
        varchar email UK
        varchar password
        varchar first_name
        varchar last_name
        boolean is_superadmin
        boolean is_verified
    }

    MEMBERSHIPS {
        uuid id PK
        uuid organization_id FK
        uuid user_id FK
        uuid role_id FK
        boolean is_active
    }

    SUBSCRIPTIONS {
        uuid id PK
        uuid organization_id FK
        uuid plan_id FK
        varchar status
        timestamp current_period_end
    }

    PROJECTS {
        uuid id PK
        uuid organization_id FK
        varchar name
        varchar status
        varchar priority
        uuid owner_id FK
    }

    TASKS {
        uuid id PK
        uuid organization_id FK
        uuid project_id FK
        varchar title
        varchar status
        varchar priority
        uuid assignee_id FK
    }

    USAGE_COUNTERS {
        uuid id PK
        uuid organization_id FK
        varchar metric_name
        bigint current_value
        bigint max_limit
    }

    INVOICES {
        uuid id PK
        uuid organization_id FK
        varchar invoice_number UK
        decimal amount_due
        varchar status
    }
```

## 2. Data Dictionary & Normalized Tables (17 Models)
1. **teamflow_users**: Custom user entity using email as primary identifier with argon2/pbkdf2 password hashing.
2. **teamflow_organizations**: Tenant entity with configurable seat, storage, and API quotas.
3. **teamflow_memberships**: Junction model binding users to organizations with assigned roles.
4. **teamflow_roles**: Role definitions (SUPER_ADMIN, ORGANIZATION_OWNER, ORGANIZATION_ADMIN, MEMBER).
5. **teamflow_permissions**: Granular permission codes assigned to roles.
6. **teamflow_subscription_plans**: Dynamic database tier definitions (Free, Pro, Enterprise).
7. **teamflow_subscriptions**: Active customer subscription states, renewal dates, and Stripe IDs.
8. **teamflow_usage_counters**: Atomic metered quota buckets enforcing billing limits.
9. **teamflow_usage_records**: Detailed telemetry event logs for analytics graphs.
10. **teamflow_invoices**: Billing records, amounts due, status, and PDF links.
11. **teamflow_invoice_items**: Granular line items for invoice calculations.
12. **teamflow_payments**: Gateway payment settlement records.
13. **teamflow_webhook_events**: Stripe event logs with unique ID constraint for idempotency.
14. **teamflow_projects**: Tenant projects with progress percentages and priorities.
15. **teamflow_tasks**: Kanban tasks with status transitions (TODO, IN_PROGRESS, IN_REVIEW, DONE).
16. **teamflow_task_comments**: Collaboration threads attached to tasks.
17. **teamflow_audit_logs**: Immutable audit trails recording actor, IP, timestamp, and mutating API calls.
