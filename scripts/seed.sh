#!/bin/bash
set -e
echo "Seeding TEAMFLOW demo enterprise data..."
cd backend && python manage.py seed_demo_data
