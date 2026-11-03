import uuid
from django.db import models
from apps.common.models import TimeStampedModel

class Organization(TimeStampedModel):
    name = models.CharField(max_length=200, db_index=True)
    slug = models.SlugField(max_length=220, unique=True, db_index=True)
    logo_url = models.URLField(blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    is_active = models.BooleanField(default=True, help_text="Can be suspended by Super Admin")
    
    # Configurable limits per tenant
    max_members = models.PositiveIntegerField(default=5)
    max_api_requests_per_month = models.PositiveIntegerField(default=1000)
    storage_limit_gb = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = 'teamflow_organizations'
        verbose_name = 'Organization'
        verbose_name_plural = 'Organizations'
        indexes = [
            models.Index(fields=['slug', 'is_active']),
        ]

    def __str__(self):
        return self.name
