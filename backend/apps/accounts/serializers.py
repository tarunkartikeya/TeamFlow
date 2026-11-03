from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from django.db import transaction, connection
from django.utils import timezone
from apps.organizations.models import Organization
from apps.memberships.models import Membership, Role
from apps.subscriptions.models import SubscriptionPlan, Subscription
from apps.usage.models import UsageCounter
from datetime import datetime, timedelta

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'full_name', 'avatar_url', 'phone_number', 'is_superadmin', 'is_verified', 'date_joined')
        read_only_fields = ('id', 'is_superadmin', 'is_verified', 'date_joined')

class TeamflowTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['full_name'] = user.full_name
        token['is_superadmin'] = user.is_superadmin

        # Establish user context in db so user can select their membership under RLS
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT set_tenant_context(%s, NULL);", [str(user.id)])
        except Exception:
            pass

        # Fetch active membership
        membership = Membership.objects.filter(user=user, is_active=True).select_related('organization', 'role').first()
        if membership:
            token['active_organization_id'] = str(membership.organization_id)
            token['active_organization_name'] = membership.organization.name
            token['role'] = membership.role.name
        else:
            token['active_organization_id'] = None
            token['active_organization_name'] = None
            token['role'] = 'SUPER_ADMIN' if user.is_superadmin else 'MEMBER'

        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user

        # Establish user context in db so user can select their memberships under RLS
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT set_tenant_context(%s, NULL);", [str(user.id)])
        except Exception:
            pass
        
        # Collect organizations user belongs to
        memberships = Membership.objects.filter(user=user, is_active=True).select_related('organization', 'role')
        org_list = [
            {
                "id": str(m.organization.id),
                "name": m.organization.name,
                "slug": m.organization.slug,
                "role": m.role.name,
            }
            for m in memberships
        ]

        active_org = org_list[0] if org_list else None

        data['user'] = UserSerializer(user).data
        data['organizations'] = org_list
        data['active_organization'] = active_org
        return data

class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, required=True)
    last_name = serializers.CharField(max_length=150, required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, min_length=8)
    organization_name = serializers.CharField(max_length=200, required=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    @transaction.atomic
    def create(self, validated_data):
        email = validated_data['email']
        password = validated_data['password']
        first_name = validated_data['first_name']
        last_name = validated_data['last_name']
        org_name = validated_data['organization_name']

        # 1. Create User
        user = User.objects.create_user(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            is_verified=True # Auto-verified for seamless SaaS onboarding
        )

        # 2. Create Organization
        slug = org_name.lower().replace(' ', '-').replace('_', '-')
        base_slug = slug
        count = 1
        while Organization.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{count}"
            count += 1

        org = Organization.objects.create(
            name=org_name,
            slug=slug,
            max_members=5,
            max_api_requests_per_month=1000,
            storage_limit_gb=1
        )

        # 3. Create or Fetch Owner Role
        owner_role, _ = Role.objects.get_or_create(
            name=Role.ORGANIZATION_OWNER,
            defaults={"description": "Full administrative control of the organization"}
        )

        # 4. Create Membership as Owner
        Membership.objects.create(
            organization=org,
            user=user,
            role=owner_role,
            is_active=True
        )

        # Establish tenant context for the newly registered user and organization
        # so PostgreSQL RLS permits creating Subscription and UsageCounter
        with connection.cursor() as cursor:
            cursor.execute("SELECT set_tenant_context(%s, %s);", [str(user.id), str(org.id)])

        # 5. Assign Free Tier Subscription
        free_plan = SubscriptionPlan.objects.filter(tier=SubscriptionPlan.FREE).first()
        if not free_plan:
            free_plan = SubscriptionPlan.objects.create(
                name="Free Plan",
                tier=SubscriptionPlan.FREE,
                price_monthly=0,
                max_members=5,
                max_api_requests_per_month=1000,
                storage_limit_gb=1,
                features={"analytics": "basic", "support": "community"}
            )

        now = timezone.now()
        Subscription.objects.create(
            organization=org,
            plan=free_plan,
            status=Subscription.ACTIVE,
            current_period_start=now,
            current_period_end=now + timedelta(days=365*10)
        )

        # 6. Initialize Usage Counters
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        period_end = (period_start + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)
        UsageCounter.objects.create(
            organization=org,
            metric_name='api_requests',
            period_start=period_start,
            period_end=period_end,
            current_value=0,
            max_limit=1000
        )

        return user
