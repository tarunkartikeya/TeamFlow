#!/bin/sh
set -e

echo "=============================================="
echo "Starting TEAMFLOW V3 Backend on Render"
echo "=============================================="

if [ -n "$DATABASE_URL" ]; then
  echo "DATABASE_URL detected. Running migrations..."
  python manage.py migrate --noinput || echo "Warning: Migration check deferred."
  
  echo "Ensuring demo accounts are seeded..."
  python manage.py seed_demo_data || echo "Demo seed note: already seeded or bypassed."
else
  echo "Notice: DATABASE_URL not yet configured. Starting server..."
fi

echo "Launching Gunicorn web server on port ${PORT:-8000}..."
exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --threads 4 --timeout 120
