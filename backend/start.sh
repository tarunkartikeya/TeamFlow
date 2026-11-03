#!/bin/sh

echo "=============================================="
echo "Starting TEAMFLOW V3 Backend on Render"
echo "=============================================="

if [ -n "$DATABASE_URL" ]; then
  echo "DATABASE_URL detected. Testing database connection & running migrations..."
  if python manage.py migrate --noinput; then
    echo "✓ Migrations completed successfully."
    python manage.py seed_demo_data || echo "Demo seed note: completed or skipped."
  else
    echo "⚠️ Warning: Database connection / migration issue detected."
    echo "If using Supabase on Render, make sure to use the Session Pooler URI on port 5432 (aws-0-[region].pooler.supabase.com) because direct 'db.*.supabase.co' is IPv6 only!"
  fi
else
  echo "Notice: DATABASE_URL not yet configured. Starting server in maintenance mode..."
fi

echo "Launching Gunicorn web server on port ${PORT:-8000}..."
exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --threads 4 --timeout 120
