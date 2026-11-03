from rest_framework.permissions import BasePermission
from apps.memberships.models import Membership, Role

class IsSuperAdmin(BasePermission):
    """Allows access only to Super Admins (Platform Owners)."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and getattr(request.user, 'is_superadmin', False))

class IsTenantMember(BasePermission):
    """Verifies the user is an active member of the request's organization."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if getattr(request.user, 'is_superadmin', False):
            return True
        tenant_id = getattr(request, 'tenant_id', None)
        if not tenant_id:
            return False
        return Membership.objects.filter(
            user=request.user,
            organization_id=tenant_id,
            is_active=True
        ).exists()

class IsTenantAdmin(BasePermission):
    """Allows access to Organization Admins and Owners."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if getattr(request.user, 'is_superadmin', False):
            return True
        tenant_id = getattr(request, 'tenant_id', None)
        if not tenant_id:
            return False
        return Membership.objects.filter(
            user=request.user,
            organization_id=tenant_id,
            role__name__in=[Role.ORGANIZATION_OWNER, Role.ORGANIZATION_ADMIN],
            is_active=True
        ).exists()

class IsTenantOwner(BasePermission):
    """Allows access strictly to Organization Owners."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if getattr(request.user, 'is_superadmin', False):
            return True
        tenant_id = getattr(request, 'tenant_id', None)
        if not tenant_id:
            return False
        return Membership.objects.filter(
            user=request.user,
            organization_id=tenant_id,
            role__name=Role.ORGANIZATION_OWNER,
            is_active=True
        ).exists()
