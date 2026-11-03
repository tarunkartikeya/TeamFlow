from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .models import Membership, Role, Invitation
from .serializers import MembershipSerializer, RoleSerializer, InviteMemberSerializer, InvitationSerializer
from apps.common.permissions import IsTenantMember, IsTenantAdmin, IsTenantOwner
from middleware.tenant_context import get_current_tenant_id
from apps.organizations.models import Organization
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model

User = get_user_model()

class MemberListView(generics.ListAPIView):
    serializer_class = MembershipSerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        tenant_id = get_current_tenant_id()
        return Membership.objects.filter(organization_id=tenant_id).select_related('user', 'role').order_by('-created_at')

class MemberDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = MembershipSerializer
    permission_classes = [IsTenantAdmin]

    def get_queryset(self):
        tenant_id = get_current_tenant_id()
        return Membership.objects.filter(organization_id=tenant_id).select_related('user', 'role')

    def perform_destroy(self, instance):
        # Prevent removing last owner
        if instance.role.name == Role.ORGANIZATION_OWNER:
            owner_count = Membership.objects.filter(
                organization=instance.organization, role__name=Role.ORGANIZATION_OWNER, is_active=True
            ).count()
            if owner_count <= 1:
                from rest_framework.exceptions import ValidationError
                raise ValidationError("Cannot remove the sole Organization Owner.")
        instance.delete()

class InviteMemberView(generics.CreateAPIView):
    serializer_class = InviteMemberSerializer
    permission_classes = [IsTenantAdmin]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        tenant_id = get_current_tenant_id()
        org = get_object_or_404(Organization, id=tenant_id)

        # Enforce subscription employee limit
        current_members_count = org.memberships.filter(is_active=True).count()
        if current_members_count >= org.max_members:
            return Response({
                "error": f"Member quota reached ({org.max_members} max). Please upgrade your subscription plan to invite more employees."
            }, status=status.HTTP_402_PAYMENT_REQUIRED)

        email = serializer.validated_data['email'].lower()
        role_name = serializer.validated_data['role_name']
        role = Role.objects.get(name=role_name)

        # Check if already a member
        if Membership.objects.filter(organization=org, user__email__iexact=email).exists():
            return Response({"error": "User is already an active member of this organization."}, status=400)

        # If user exists, add them directly, otherwise create invitation
        existing_user = User.objects.filter(email__iexact=email).first()
        if existing_user:
            membership = Membership.objects.create(
                organization=org,
                user=existing_user,
                role=role,
                is_active=True
            )
            return Response({
                "message": f"Added {email} directly to organization.",
                "membership": MembershipSerializer(membership).data
            }, status=status.HTTP_201_CREATED)

        invitation = Invitation.objects.create(
            organization=org,
            email=email,
            role=role,
            invited_by=request.user
        )

        return Response({
            "message": f"Invitation created and dispatched for {email}.",
            "invitation": InvitationSerializer(invitation).data
        }, status=status.HTTP_201_CREATED)

class RoleListView(generics.ListAPIView):
    queryset = Role.objects.exclude(name=Role.SUPER_ADMIN)
    serializer_class = RoleSerializer
    permission_classes = [permissions.IsAuthenticated]
