import uuid
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ('organizations', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='UsageCounter',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('metric_name', models.CharField(choices=[('api_requests', 'API Requests'), ('storage_bytes', 'Storage Bytes')], db_index=True, max_length=50)),
                ('period_start', models.DateTimeField(db_index=True)),
                ('period_end', models.DateTimeField(db_index=True)),
                ('current_value', models.BigIntegerField(default=0)),
                ('max_limit', models.BigIntegerField(default=1000)),
                ('organization', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='usage_counters', to='organizations.organization')),
            ],
            options={
                'db_table': 'teamflow_usage_counters',
            },
        ),
        migrations.CreateModel(
            name='UsageRecord',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('metric_name', models.CharField(db_index=True, max_length=50)),
                ('amount', models.IntegerField(default=1)),
                ('endpoint', models.CharField(blank=True, max_length=255)),
                ('status_code', models.PositiveSmallIntegerField(default=200)),
                ('timestamp', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('organization', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='usage_records', to='organizations.organization')),
            ],
            options={
                'db_table': 'teamflow_usage_records',
                'ordering': ['-timestamp'],
            },
        ),
        migrations.AddIndex(
            model_name='usagecounter',
            index=models.Index(fields=['organization', 'metric_name'], name='teamflow_us_organiz_8f912a_idx'),
        ),
        migrations.AddIndex(
            model_name='usagecounter',
            index=models.Index(fields=['period_start', 'period_end'], name='teamflow_us_period__288da4_idx'),
        ),
        migrations.AlterUniqueTogether(
            name='usagecounter',
            unique_together={('organization', 'metric_name', 'period_start', 'period_end')},
        ),
        migrations.AddConstraint(
            model_name='usagecounter',
            constraint=models.CheckConstraint(check=models.Q(('current_value__lte', models.F('max_limit'))), name='check_quota_not_exceeded'),
        ),
        migrations.AddIndex(
            model_name='usagerecord',
            index=models.Index(fields=['organization', 'timestamp'], name='teamflow_us_organiz_0cb490_idx'),
        ),
        migrations.AddIndex(
            model_name='usagerecord',
            index=models.Index(fields=['organization', 'metric_name'], name='teamflow_us_organiz_1aa48f_idx'),
        ),
    ]
