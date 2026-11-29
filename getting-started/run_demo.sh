#!/usr/bin/env bash
# Rebuilds the throwaway Getting Started demo: an EMPTY Postgres database 'gs_demo' (no seed: the capture signs up through the real
# sign-up screen), the real backend with sign-up switched on for this local run only, the real web app (Vite), then runs capture.mjs.
# usage: SP=<scratch dir with venv/> bash run_demo.sh      (NOCAPTURE=1 to only start the servers)
# needs: postgres running (user postgres/postgres), mega-net-erp-cloud checkout at ${ERP_HOME:-/home/user}/mega-net-erp-cloud,
# web checkout at ${ERP_HOME:-/home/user}/mega-net-erp-cloud-web (npm ci done), venv with the backend's requirements.txt
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
export SECRET_KEY=$(head -c24 /dev/urandom | base64) DEBUG=True DJANGO_ENV=development DATABASE_URL=postgres://postgres:postgres@localhost:5432/gs_demo \
  ALLOWED_HOSTS=localhost,127.0.0.1,testserver CORS_ALLOWED_ORIGINS=http://127.0.0.1:5173 REGISTRATION_ENABLED=true
pkill -f "demo_server.py" || true
su postgres -c "psql -q -c 'DROP DATABASE IF EXISTS gs_demo' -c 'CREATE DATABASE gs_demo'" 2>&1 | grep -v NOTICE || true
cd ${ERP_HOME:-/home/user}/mega-net-erp-cloud && $SP/venv/bin/python manage.py migrate -v0
nohup $SP/venv/bin/python $HERE/demo_server.py runserver 127.0.0.1:8000 --noreload > $SP/backend.log 2>&1 &
cd ${ERP_HOME:-/home/user}/mega-net-erp-cloud-web && (curl -s -o /dev/null http://127.0.0.1:5173/ || (VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1 nohup npx vite --host 127.0.0.1 --port 5173 > $SP/vite.log 2>&1 &)); sleep 8
[ -n "$NOCAPTURE" ] && exit 0
cd $HERE && PLAYWRIGHT_PATH=/opt/node22/lib/node_modules/playwright SP=$SP node capture.mjs
