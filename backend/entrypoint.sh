#!/bin/sh
set -e

echo "=========================================================="
echo "Starting TEAMFLOW V3 Backend Initialization"
echo "=========================================================="

echo "Waiting for PostgreSQL ($DB_HOST:$DB_PORT) to be healthy..."
while ! nc -z $DB_HOST $DB_PORT; do
  sleep 0.5
done
echo "PostgreSQL is ready!"

echo "Waiting for Redis (redis:6379)..."
while ! nc -z redis 6379; do
  sleep 0.5
done
echo "Redis is ready!"

# Only execute migrations and demo data seeding on web server startup or explicit flag
CMD_LINE="$*"
if echo "$CMD_LINE" | grep -qE "runserver|gunicorn" || [ "$RUN_MIGRATIONS" = "true" ] || [ -z "$CMD_LINE" ]; then
  if [ -n "$MIGRATION_DB_USER" ] && [ -n "$MIGRATION_DB_PASSWORD" ]; then
    echo "Running database migrations as migration role ($MIGRATION_DB_USER)..."
    DB_USER=$MIGRATION_DB_USER DB_PASSWORD=$MIGRATION_DB_PASSWORD python manage.py migrate --noinput

    echo "Collecting static assets..."
    python manage.py collectstatic --noinput

    echo "Seeding demonstration data..."
    DB_USER=$MIGRATION_DB_USER DB_PASSWORD=$MIGRATION_DB_PASSWORD python manage.py seed_demo_data
  else
    echo "Skipping migrations: MIGRATION_DB_USER not set."
  fi
else
  echo "Background worker process detected ($CMD_LINE) - skipping migrations and seed."
fi

echo "TEAMFLOW V3 initialization completed successfully. Launching process..."
exec "$@"
