import uuid
from django.db import models
from django.core.exceptions import PermissionDenied
from middleware.tenant_context import get_current_tenant_id, get_current_user

class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class TenantManager(models.Manager):
    """
    Custom model manager that automatically filters queries by the current tenant ID,
    ensuring application-level isolation in addition to PostgreSQL RLS kernel policies.
    """
    def get_queryset(self):
        qs = super().get_queryset()
        user = get_current_user()
        if user and getattr(user, 'is_superadmin', False):
            return qs # Super Admin can inspect all records
        tenant_id = get_current_tenant_id()
        if tenant_id:
            return qs.filter(organization_id=tenant_id)
        return qs

    def unfiltered(self):
        """Explicit escape hatch for system jobs or Super Admin queries"""
        return super().get_queryset()

class TenantModel(TimeStampedModel):
    """
    Base model for all tenant-owned entities.
    Enforces organization association, prevents cross-tenant injection on save,
    and uses TenantManager.
    """
    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_related",
        db_index=True
    )

    objects = TenantManager()
    all_objects = models.Manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        active_tenant = get_current_tenant_id()
        user = get_current_user()
        is_super = user and getattr(user, 'is_superadmin', False)

        if not self.organization_id:
            if active_tenant:
                self.organization_id = active_tenant
        elif active_tenant and str(self.organization_id) != str(active_tenant) and not is_super:
            raise PermissionDenied(
                f"Cross-tenant object modification rejected. Record organization ({self.organization_id}) "
                f"does not match active tenant ({active_tenant})."
            )

        super().save(*args, **kwargs)
