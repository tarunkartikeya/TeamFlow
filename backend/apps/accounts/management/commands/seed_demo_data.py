from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import connection
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from apps.organizations.models import Organization
from apps.memberships.models import Role, Membership
from apps.subscriptions.models import SubscriptionPlan, Subscription
from apps.projects.models import Project
from apps.tasks.models import Task, TaskComment
from apps.usage.models import UsageCounter, UsageRecord
from apps.billing.models import Invoice, InvoiceItem, Payment
from apps.notifications.models import Notification

User = get_user_model()

class Command(BaseCommand):
    help = 'Seeds realistic enterprise demonstration data for TEAMFLOW SaaS'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Initializing TEAMFLOW database seed..."))

        # 1. Create Roles
        owner_role, _ = Role.objects.get_or_create(
            name=Role.ORGANIZATION_OWNER,
            defaults={"description": "Full administrative control of the workspace"}
        )
        admin_role, _ = Role.objects.get_or_create(
            name=Role.ORGANIZATION_ADMIN,
            defaults={"description": "Workspace administration, project and member management"}
        )
        member_role, _ = Role.objects.get_or_create(
            name=Role.MEMBER,
            defaults={"description": "Standard collaborator with assigned project and task access"}
        )
        self.stdout.write(self.style.SUCCESS("✓ RBAC Roles verified"))

        # 2. Create Subscription Plans
        free_plan, _ = SubscriptionPlan.objects.get_or_create(
            tier=SubscriptionPlan.FREE,
            defaults={
                "name": "Free Tier",
                "description": "Essential workspace collaboration for small teams",
                "price_monthly": Decimal('0.00'),
                "price_yearly": Decimal('0.00'),
                "max_members": 5,
                "max_api_requests_per_month": 1000,
                "storage_limit_gb": 1,
                "features": {
                    "projects": "Up to 3 active projects",
                    "analytics": "Basic 7-day analytics",
                    "support": "Community Discord",
                    "storage": "1 GB secure cloud storage"
                }
            }
        )

        pro_plan, _ = SubscriptionPlan.objects.get_or_create(
            tier=SubscriptionPlan.PRO,
            defaults={
                "name": "Professional Plan",
                "description": "Powerful collaboration tools for growing high-velocity teams",
                "price_monthly": Decimal('49.00'),
                "price_yearly": Decimal('490.00'),
                "max_members": 25,
                "max_api_requests_per_month": 10000,
                "storage_limit_gb": 10,
                "features": {
                    "projects": "Unlimited projects & tasks",
                    "analytics": "Advanced 30-day usage analytics",
                    "support": "Priority 24/7 email & chat support",
                    "storage": "10 GB high-speed storage",
                    "custom_roles": "Role-based permission sets"
                }
            }
        )

        enterprise_plan, _ = SubscriptionPlan.objects.get_or_create(
            tier=SubscriptionPlan.ENTERPRISE,
            defaults={
                "name": "Enterprise Scale",
                "description": "Comprehensive security, governance and scale for large organizations",
                "price_monthly": Decimal('199.00'),
                "price_yearly": Decimal('1990.00'),
                "max_members": 100,
                "max_api_requests_per_month": 100000,
                "storage_limit_gb": 100,
                "features": {
                    "projects": "Unlimited projects with custom workflows",
                    "analytics": "Full real-time audit logs & telemetry",
                    "support": "Dedicated Customer Success Manager",
                    "storage": "100 GB enterprise storage",
                    "sso": "SAML & Okta SSO integration",
                    "sla": "99.99% uptime guarantee"
                }
            }
        )
        self.stdout.write(self.style.SUCCESS("✓ Subscription Plans verified"))

        # 3. Create Super Admin User
        super_admin, created = User.objects.get_or_create(
            email='superadmin@teamflow.io',
            defaults={
                'first_name': 'Alexander',
                'last_name': 'Vance',
                'is_staff': True,
                'is_superuser': True,
                'is_superadmin': True,
                'is_verified': True
            }
        )
        if created:
            super_admin.set_password('Password123!')
            super_admin.save()
            self.stdout.write(self.style.SUCCESS(f"✓ Super Admin created: {super_admin.email} (Password: Password123!)"))

        # Establish superadmin context in PostgreSQL so RLS allows cross-tenant seeding
        with connection.cursor() as cursor:
            cursor.execute("SELECT set_tenant_context(%s, NULL);", [str(super_admin.id)])

        now = timezone.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)

        # 4. Create Organization 1: Acme Technologies (Pro Plan)
        acme_org, _ = Organization.objects.get_or_create(
            slug='acme-technologies',
            defaults={
                'name': 'Acme Technologies',
                'website': 'https://acme.tech',
                'max_members': pro_plan.max_members,
                'max_api_requests_per_month': pro_plan.max_api_requests_per_month,
                'storage_limit_gb': pro_plan.storage_limit_gb,
                'is_active': True
            }
        )

        # Users for Acme
        owner_user, _ = User.objects.get_or_create(
            email='owner@acme.com',
            defaults={'first_name': 'Sarah', 'last_name': 'Connor', 'is_verified': True}
        )
        owner_user.set_password('Password123!')
        owner_user.save()

        admin_user, _ = User.objects.get_or_create(
            email='admin@acme.com',
            defaults={'first_name': 'Marcus', 'last_name': 'Wright', 'is_verified': True}
        )
        admin_user.set_password('Password123!')
        admin_user.save()

        member_user, _ = User.objects.get_or_create(
            email='member@acme.com',
            defaults={'first_name': 'Kyle', 'last_name': 'Reese', 'is_verified': True}
        )
        member_user.set_password('Password123!')
        member_user.save()

        # Memberships
        Membership.objects.get_or_create(organization=acme_org, user=owner_user, defaults={'role': owner_role})
        Membership.objects.get_or_create(organization=acme_org, user=admin_user, defaults={'role': admin_role})
        Membership.objects.get_or_create(organization=acme_org, user=member_user, defaults={'role': member_role})

        # Subscription for Acme
        Subscription.objects.get_or_create(
            organization=acme_org,
            defaults={
                'plan': pro_plan,
                'status': Subscription.ACTIVE,
                'current_period_start': now - timedelta(days=15),
                'current_period_end': now + timedelta(days=15),
                'stripe_customer_id': 'cus_mock_acme_001',
                'stripe_subscription_id': 'sub_mock_acme_pro_001'
            }
        )

        # Usage Counter for Acme
        UsageCounter.objects.get_or_create(
            organization=acme_org,
            metric_name='api_requests',
            period_start=month_start,
            period_end=month_end,
            defaults={
                'current_value': 3420,
                'max_limit': pro_plan.max_api_requests_per_month
            }
        )

        # Projects for Acme
        proj1, _ = Project.objects.get_or_create(
            organization=acme_org,
            name='Cloud Infrastructure Migration',
            defaults={
                'description': 'Migrate monolithic services to AWS EKS microservices architecture.',
                'status': Project.ACTIVE,
                'priority': Project.HIGH,
                'owner': owner_user,
                'start_date': (now - timedelta(days=20)).date(),
                'target_end_date': (now + timedelta(days=40)).date()
            }
        )

        proj2, _ = Project.objects.get_or_create(
            organization=acme_org,
            name='Customer Portal v2.0',
            defaults={
                'description': 'Redesign React client frontend with Tailwind CSS and performance upgrades.',
                'status': Project.ACTIVE,
                'priority': Project.MEDIUM,
                'owner': admin_user,
                'start_date': (now - timedelta(days=10)).date(),
                'target_end_date': (now + timedelta(days=30)).date()
            }
        )

        # Tasks for Acme
        tasks_data = [
            (proj1, "Deploy PostgreSQL RDS Multi-AZ instance", "Configure automated backups, encryption at rest, and RLS policies.", Task.DONE, Task.HIGH, admin_user),
            (proj1, "Set up Redis cluster for caching & Celery", "Establish sentinel nodes with 99.99% availability.", Task.IN_PROGRESS, Task.HIGH, member_user),
            (proj1, "Configure Terraform CI/CD pipeline", "Automate staging deployment via GitHub Actions.", Task.TODO, Task.MEDIUM, admin_user),
            (proj2, "Figma design system token export", "Export color palette, typography and elevation tokens.", Task.DONE, Task.LOW, member_user),
            (proj2, "Implement responsive navigation sidebar", "Include collapsible submenus, active route indicators, and mobile overlay.", Task.IN_PROGRESS, Task.HIGH, member_user),
            (proj2, "Build interactive Recharts usage graphs", "Render 30-day API consumption trends with gradient fills.", Task.IN_REVIEW, Task.MEDIUM, member_user),
            (proj2, "End-to-End Cypress test coverage", "Write integration tests for checkout and user authentication flows.", Task.TODO, Task.URGENT, admin_user),
        ]

        for p, title, desc, st, pri, asg in tasks_data:
            t, _ = Task.objects.get_or_create(
                organization=acme_org,
                project=p,
                title=title,
                defaults={
                    'description': desc,
                    'status': st,
                    'priority': pri,
                    'assignee': asg,
                    'creator': owner_user,
                    'due_date': (now + timedelta(days=5)).date(),
                    'estimated_hours': Decimal('8.0')
                }
            )

        # Invoices for Acme
        inv1, _ = Invoice.objects.get_or_create(
            organization=acme_org,
            invoice_number='INV-202610-ACME01',
            defaults={
                'amount_due': Decimal('49.00'),
                'amount_paid': Decimal('49.00'),
                'currency': 'usd',
                'status': Invoice.PAID,
                'billing_period_start': now - timedelta(days=45),
                'billing_period_end': now - timedelta(days=15),
            }
        )
        InvoiceItem.objects.get_or_create(
            organization=acme_org,
            invoice=inv1,
            description="TEAMFLOW Pro Plan Monthly Subscription",
            defaults={'quantity': 1, 'unit_price': Decimal('49.00'), 'total_amount': Decimal('49.00')}
        )
        Payment.objects.get_or_create(
            organization=acme_org,
            invoice=inv1,
            amount=Decimal('49.00'),
            defaults={'status': Payment.SUCCEEDED, 'payment_method': 'MasterCard ending in 4242'}
        )

        # 5. Create Organization 2: Nova Solutions (Free Plan)
        nova_org, _ = Organization.objects.get_or_create(
            slug='nova-solutions',
            defaults={
                'name': 'Nova Solutions',
                'website': 'https://novasolutions.io',
                'max_members': free_plan.max_members,
                'max_api_requests_per_month': free_plan.max_api_requests_per_month,
                'storage_limit_gb': free_plan.storage_limit_gb,
                'is_active': True
            }
        )
        nova_owner, _ = User.objects.get_or_create(
            email='owner@novasolutions.com',
            defaults={'first_name': 'Elena', 'last_name': 'Rostova', 'is_verified': True}
        )
        nova_owner.set_password('Password123!')
        nova_owner.save()

        Membership.objects.get_or_create(organization=nova_org, user=nova_owner, defaults={'role': owner_role})
        Subscription.objects.get_or_create(
            organization=nova_org,
            defaults={
                'plan': free_plan,
                'status': Subscription.ACTIVE,
                'current_period_start': now - timedelta(days=5),
                'current_period_end': now + timedelta(days=360),
            }
        )
        UsageCounter.objects.get_or_create(
            organization=nova_org,
            metric_name='api_requests',
            period_start=month_start,
            period_end=month_end,
            defaults={'current_value': 480, 'max_limit': 1000}
        )

        nova_proj, _ = Project.objects.get_or_create(
            organization=nova_org,
            name='Internal Knowledge Base',
            defaults={
                'description': 'Centralized technical documentation and developer playbooks.',
                'status': Project.ACTIVE,
                'priority': Project.MEDIUM,
                'owner': nova_owner
            }
        )
        Task.objects.get_or_create(
            organization=nova_org,
            project=nova_proj,
            title='Draft Onboarding Engineering Guide',
            defaults={
                'description': 'Write guidelines for local Docker environment setup.',
                'status': Task.TODO,
                'priority': Task.MEDIUM,
                'assignee': nova_owner,
                'creator': nova_owner
            }
        )

        with connection.cursor() as cursor:
            cursor.execute("SELECT clear_tenant_context();")

        self.stdout.write(self.style.SUCCESS("✓ Seed organizations, users, memberships, projects, tasks, and billing created successfully!"))
