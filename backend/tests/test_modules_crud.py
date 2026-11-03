import pytest
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from apps.organizations.models import Organization
from apps.memberships.models import Role, Membership
from apps.subscriptions.models import SubscriptionPlan, Subscription
from apps.projects.models import Project
from apps.tasks.models import Task, TaskComment
from apps.billing.models import Invoice, InvoiceItem
from apps.usage.models import UsageCounter
from apps.notifications.models import Notification
from middleware.tenant_context import tenant_context

User = get_user_model()

@pytest.fixture
def test_setup():
    # Roles
    owner_role, _ = Role.objects.get_or_create(name=Role.ORGANIZATION_OWNER)
    admin_role, _ = Role.objects.get_or_create(name=Role.ORGANIZATION_ADMIN)
    member_role, _ = Role.objects.get_or_create(name=Role.MEMBER)

    # Organization
    org = Organization.objects.create(name="Omega Corp", slug="omega-corp", max_members=10)

    # Users
    owner = User.objects.create_user(email="owner@omega.com", password="Password123!", first_name="Owner", last_name="User")
    admin = User.objects.create_user(email="admin@omega.com", password="Password123!", first_name="Admin", last_name="User")
    member = User.objects.create_user(email="member@omega.com", password="Password123!", first_name="Member", last_name="User")

    # Memberships
    Membership.objects.create(organization=org, user=owner, role=owner_role)
    Membership.objects.create(organization=org, user=admin, role=admin_role)
    Membership.objects.create(organization=org, user=member, role=member_role)

    # Subscription Plan & Subscription
    plan, _ = SubscriptionPlan.objects.get_or_create(
        tier=SubscriptionPlan.PRO,
        defaults={
            "name": "Pro Tier",
            "price_monthly": Decimal("49.00"),
            "max_members": 20,
            "max_api_requests_per_month": 50000
        }
    )
    sub = Subscription.objects.create(
        organization=org,
        plan=plan,
        status=Subscription.ACTIVE,
        current_period_start=timezone.now(),
        current_period_end=timezone.now() + timedelta(days=30)
    )

    # Usage Counter
    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)
    UsageCounter.objects.create(
        organization=org,
        metric_name='api_requests',
        period_start=month_start,
        period_end=month_end,
        current_value=150,
        max_limit=50000
    )

    return {
        "org": org,
        "owner": owner,
        "admin": admin,
        "member": member,
        "owner_role": owner_role,
        "admin_role": admin_role,
        "member_role": member_role,
        "plan": plan,
        "subscription": sub
    }


def get_authenticated_client(user, org_id):
    client = APIClient()
    client.force_authenticate(user=user)
    client.credentials(HTTP_X_ORGANIZATION_ID=str(org_id))
    return client


@pytest.mark.django_db
class TestProjectsCRUD:
    def test_project_lifecycle(self, test_setup):
        org = test_setup["org"]
        admin = test_setup["admin"]
        member = test_setup["member"]

        admin_client = get_authenticated_client(admin, org.id)
        member_client = get_authenticated_client(member, org.id)

        # 1. Create project as Admin
        payload = {
            "name": "Backend Refactor",
            "description": "Refactoring Django models and views",
            "status": Project.ACTIVE,
            "priority": Project.HIGH
        }
        resp = admin_client.post("/api/projects/", payload, format="json")
        assert resp.status_code == 201
        project_id = resp.data["id"]

        # 2. Regular member cannot create project (IsTenantAdmin required)
        member_resp = member_client.post("/api/projects/", {"name": "Unauthorized Project"}, format="json")
        assert member_resp.status_code == 403

        # 3. Retrieve project
        get_resp = member_client.get(f"/api/projects/{project_id}/")
        assert get_resp.status_code == 200
        assert get_resp.data["name"] == "Backend Refactor"

        # 4. Search & filter projects
        list_resp = member_client.get("/api/projects/?search=Refactor&priority=HIGH")
        assert list_resp.status_code == 200
        assert len(list_resp.data.get("results", list_resp.data)) >= 1

        # 5. Update project as Admin
        patch_resp = admin_client.patch(f"/api/projects/{project_id}/", {"priority": Project.LOW}, format="json")
        assert patch_resp.status_code == 200
        assert patch_resp.data["priority"] == Project.LOW

        # 6. Delete project as Admin
        del_resp = admin_client.delete(f"/api/projects/{project_id}/")
        assert del_resp.status_code == 204


@pytest.mark.django_db
class TestTasksAndKanban:
    def test_tasks_lifecycle_and_kanban(self, test_setup):
        org = test_setup["org"]
        admin = test_setup["admin"]
        member = test_setup["member"]

        with tenant_context(org.id, user_id=admin.id):
            project = Project.objects.create(organization=org, name="Mobile App", owner=admin)

        client = get_authenticated_client(member, org.id)

        # 1. Create task
        task_data = {
            "project": str(project.id),
            "title": "Design Onboarding Flow",
            "description": "Create screens in Figma",
            "status": Task.TODO,
            "priority": Task.MEDIUM,
            "estimated_hours": "6.00"
        }
        resp = client.post("/api/tasks/", task_data, format="json")
        assert resp.status_code == 201
        task_id = resp.data["id"]

        # 2. Change status
        status_resp = client.post(f"/api/tasks/{task_id}/change_status/", {"status": Task.IN_PROGRESS}, format="json")
        assert status_resp.status_code == 200
        assert status_resp.data["status"] == Task.IN_PROGRESS

        # 3. Add comment
        comment_resp = client.post(f"/api/tasks/{task_id}/add_comment/", {"content": "Initial sketches ready"}, format="json")
        assert comment_resp.status_code == 201
        assert comment_resp.data["content"] == "Initial sketches ready"

        # 4. Kanban board endpoint
        kanban_resp = client.get(f"/api/tasks/kanban_board/?project={project.id}")
        assert kanban_resp.status_code == 200
        assert "IN_PROGRESS" in kanban_resp.data
        in_progress_tasks = kanban_resp.data["IN_PROGRESS"]
        assert any(t["id"] == task_id for t in in_progress_tasks)


@pytest.mark.django_db
class TestMembershipsAndInvitations:
    def test_member_list_and_invite(self, test_setup):
        org = test_setup["org"]
        admin = test_setup["admin"]
        member = test_setup["member"]

        admin_client = get_authenticated_client(admin, org.id)
        member_client = get_authenticated_client(member, org.id)

        # 1. List members
        list_resp = member_client.get("/api/members/")
        assert list_resp.status_code == 200
        assert len(list_resp.data.get("results", list_resp.data)) >= 3

        # 2. Invite member as admin
        invite_data = {
            "email": "newcolleague@omega.com",
            "role_name": Role.MEMBER
        }
        inv_resp = admin_client.post("/api/members/invite/", invite_data, format="json")
        assert inv_resp.status_code == 201
        assert "invitation" in inv_resp.data
        assert "id" in inv_resp.data["invitation"]

        # 3. Member cannot invite
        unauth_resp = member_client.post("/api/members/invite/", invite_data, format="json")
        assert unauth_resp.status_code == 403


@pytest.mark.django_db
class TestSubscriptionsAndInvoices:
    def test_subscriptions_and_invoice_download(self, test_setup):
        org = test_setup["org"]
        owner = test_setup["owner"]

        with tenant_context(org.id, user_id=owner.id):
            invoice = Invoice.objects.create(
                organization=org,
                invoice_number="INV-OMEGA-TEST-001",
                amount_due=Decimal("49.00"),
                amount_paid=Decimal("49.00"),
                status=Invoice.PAID,
                billing_period_start=timezone.now() - timedelta(days=30),
                billing_period_end=timezone.now()
            )
            InvoiceItem.objects.create(
                organization=org,
                invoice=invoice,
                description="Omega Pro Subscription",
                quantity=1,
                unit_price=Decimal("49.00"),
                total_amount=Decimal("49.00")
            )

        client = get_authenticated_client(owner, org.id)

        # 1. Retrieve current subscription
        sub_resp = client.get("/api/subscriptions/current/")
        assert sub_resp.status_code == 200
        assert sub_resp.data["status"] == Subscription.ACTIVE

        # 2. List plans
        plans_resp = client.get("/api/subscriptions/plans/")
        assert plans_resp.status_code == 200

        # 3. List invoices
        inv_resp = client.get("/api/billing/invoices/")
        assert inv_resp.status_code == 200
        assert len(inv_resp.data.get("results", inv_resp.data)) >= 1

        # 4. Download PDF buffer
        pdf_resp = client.get(f"/api/billing/invoices/{invoice.id}/download/")
        assert pdf_resp.status_code == 200
        assert pdf_resp["Content-Type"] == "application/pdf"
        assert len(pdf_resp.content) > 0

        # 5. Export CSV
        csv_resp = client.get("/api/billing/invoices/export/csv/")
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp["Content-Type"]
        assert b"INV-OMEGA-TEST-001" in csv_resp.content


@pytest.mark.django_db
class TestNotificationsFlow:
    def test_notifications_read_actions(self, test_setup):
        org = test_setup["org"]
        member = test_setup["member"]

        with tenant_context(org.id, user_id=member.id):
            notif1 = Notification.objects.create(
                organization=org,
                user=member,
                title="Task Assigned",
                message="You were assigned a new task",
                is_read=False
            )
            notif2 = Notification.objects.create(
                organization=org,
                user=member,
                title="Project Update",
                message="Project target date changed",
                is_read=False
            )

        client = get_authenticated_client(member, org.id)

        # 1. List notifications
        list_resp = client.get("/api/notifications/")
        assert list_resp.status_code == 200
        results = list_resp.data.get("results", list_resp.data)
        assert len(results) >= 2

        # 2. Mark single notification read
        mark_resp = client.post(f"/api/notifications/{notif1.id}/mark_read/")
        assert mark_resp.status_code == 200
        notif1.refresh_from_db()
        assert notif1.is_read is True

        # 3. Mark all read
        mark_all_resp = client.post("/api/notifications/mark_all_read/")
        assert mark_all_resp.status_code == 200
        notif2.refresh_from_db()
        assert notif2.is_read is True
