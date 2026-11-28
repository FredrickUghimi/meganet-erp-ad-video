#!/usr/bin/env bash
# Rebuilds the throwaway Users and Roles demo backend + captures the screens. usage: SP=<scratch dir with venv/> bash run_demo.sh
# needs: postgres running (user postgres/postgres), mega-net-erp-cloud checkout at ${ERP_HOME:-/home/user}/mega-net-erp-cloud,
# web checkout at ${ERP_HOME:-/home/user}/mega-net-erp-cloud-web (npm ci done), venv with the backend's requirements.txt
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
export SECRET_KEY=$(head -c24 /dev/urandom | base64) DEBUG=True DJANGO_ENV=development DATABASE_URL=postgres://postgres:postgres@localhost:5432/users_demo \
  ALLOWED_HOSTS=localhost,127.0.0.1,testserver CORS_ALLOWED_ORIGINS=http://127.0.0.1:5173 REGISTRATION_ENABLED=true TOKEN_OUT=$SP/token.txt
pkill -f "manage.py runserver" || true
su postgres -c "psql -q -c 'DROP DATABASE IF EXISTS users_demo' -c 'CREATE DATABASE users_demo'" 2>&1 | grep -v NOTICE || true
cd ${ERP_HOME:-/home/user}/mega-net-erp-cloud && $SP/venv/bin/python manage.py migrate -v0
$SP/venv/bin/python manage.py shell < $HERE/seed_demo.py
nohup $SP/venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload > $SP/backend.log 2>&1 &
cd ${ERP_HOME:-/home/user}/mega-net-erp-cloud-web && (curl -s -o /dev/null http://127.0.0.1:5173/ || (VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1 nohup npx vite --host 127.0.0.1 --port 5173 > $SP/vite.log 2>&1 &)); sleep 8
[ -n "$NOCAPTURE" ] && exit 0
cd $HERE && TOKEN_FILE=$SP/token.txt PLAYWRIGHT_PATH=/opt/node22/lib/node_modules/playwright node capture.mjs
