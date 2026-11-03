import uuid
from django.db import models
from django.conf import settings
from apps.common.models import TimeStampedModel
from django.utils import timezone

class Role(models.Model):
    SUPER_ADMIN = 'SUPER_ADMIN'
    ORGANIZATION_OWNER = 'ORGANIZATION_OWNER'
    ORGANIZATION_ADMIN = 'ORGANIZATION_ADMIN'
    MEMBER = 'MEMBER'

    ROLE_CHOICES = (
        (SUPER_ADMIN, 'Super Admin'),
        (ORGANIZATION_OWNER, 'Organization Owner'),
        (ORGANIZATION_ADMIN, 'Organization Admin'),
        (MEMBER, 'Member'),
    )

    name = models.CharField(max_length=50, unique=True, choices=ROLE_CHOICES)
    description = models.TextField(blank=True)

    class Meta:
        db_table = 'teamflow_roles'

    def __str__(self):
        return self.get_name_display()

class Permission(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=100, unique=True)
    roles = models.ManyToManyField(Role, related_name='permissions', blank=True)

    class Meta:
        db_table = 'teamflow_permissions'

    def __str__(self):
        return self.name

class Membership(TimeStampedModel):
    organization = models.ForeignKey('organizations.Organization', on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memberships')
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name='memberships')
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'teamflow_memberships'
        unique_together = ('organization', 'user')
        indexes = [
            models.Index(fields=['organization', 'user']),
            models.Index(fields=['organization', 'role']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.organization.name} ({self.role.name})"

class Invitation(TimeStampedModel):
    PENDING = 'PENDING'
    ACCEPTED = 'ACCEPTED'
    EXPIRED = 'EXPIRED'
    REVOKED = 'REVOKED'

    STATUS_CHOICES = (
        (PENDING, 'Pending'),
        (ACCEPTED, 'Accepted'),
        (EXPIRED, 'Expired'),
        (REVOKED, 'Revoked'),
    )

    organization = models.ForeignKey('organizations.Organization', on_delete=models.CASCADE, related_name='invitations')
    email = models.EmailField()
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='sent_invitations')
    expires_at = models.DateTimeField()

    class Meta:
        db_table = 'teamflow_invitations'
        indexes = [
            models.Index(fields=['organization', 'email', 'status']),
            models.Index(fields=['token']),
        ]

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timezone.timedelta(days=7)
        super().save(*args, **kwargs)
