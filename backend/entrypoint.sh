#!/bin/sh
set -e

echo "=========================================================="
echo "Starting TEAMFLOW V3 Backend Initialization"
echo "=========================================================="

echo "Verifying database connection..."
python -c "
import os, sys, time, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from django.db import connection

for attempt in range(1, 31):
    try:
        connection.ensure_connection()
        print('Database connection established successfully.')
        sys.exit(0)
    except Exception as e:
        print(f'Waiting for database ({attempt}/30): {e}')
        time.sleep(1)
sys.exit(1)
" || { echo "Database connection failed after 30 seconds"; exit 1; }

# Execute migrations and static collection on web startup or explicit flag
CMD_LINE="$*"
if echo "$CMD_LINE" | grep -qE "runserver|gunicorn" || [ "$RUN_MIGRATIONS" = "true" ] || [ -z "$CMD_LINE" ]; then
  if [ -n "$MIGRATION_DB_USER" ] && [ -n "$MIGRATION_DB_PASSWORD" ]; then
    echo "Running database migrations as migration role ($MIGRATION_DB_USER)..."
    DB_USER=$MIGRATION_DB_USER DB_PASSWORD=$MIGRATION_DB_PASSWORD python manage.py migrate --noinput
  else
    echo "Running database migrations..."
    python manage.py migrate --noinput
  fi

  echo "Collecting static assets..."
  python manage.py collectstatic --noinput || true

  if [ "$SEED_DEMO_DATA" = "true" ] || [ "$SEED_DEMO_DATA" = "1" ]; then
    echo "Seeding demonstration data..."
    if [ -n "$MIGRATION_DB_USER" ] && [ -n "$MIGRATION_DB_PASSWORD" ]; then
      DB_USER=$MIGRATION_DB_USER DB_PASSWORD=$MIGRATION_DB_PASSWORD python manage.py seed_demo_data
    else
      python manage.py seed_demo_data
    fi
  fi
else
  echo "Background worker process detected ($CMD_LINE) - skipping migrations and seed."
fi

echo "TEAMFLOW V3 initialization completed successfully. Launching process..."
exec "$@"
