#!/bin/bash
set -e
echo "Running TEAMFLOW automated test suite..."
cd backend && pytest -v
