import uuid
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Organization',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(db_index=True, max_length=200)),
                ('slug', models.SlugField(max_length=220, unique=True)),
                ('logo_url', models.URLField(blank=True, null=True)),
                ('website', models.URLField(blank=True, null=True)),
                ('is_active', models.BooleanField(default=True, help_text='Can be suspended by Super Admin')),
                ('max_members', models.PositiveIntegerField(default=5)),
                ('max_api_requests_per_month', models.PositiveIntegerField(default=1000)),
                ('storage_limit_gb', models.PositiveIntegerField(default=1)),
            ],
            options={
                'verbose_name': 'Organization',
                'verbose_name_plural': 'Organizations',
                'db_table': 'teamflow_organizations',
                'indexes': [
                    models.Index(fields=['slug', 'is_active'], name='teamflow_or_slug_e18239_idx'),
                ],
            },
        ),
    ]
