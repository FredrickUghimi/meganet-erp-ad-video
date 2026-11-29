"""Runs the REAL Mega-Net ERP Cloud backend (manage.py runserver) for the capture, with ONE demo-only change: the currency
symbol is left out of formatted amounts (apps.business_settings.currencies.currency_prefix returns ""), so the invoice PDF the
real backend renders carries numbers only, like the front-end text the capture scrubs. Nothing else is touched.
usage (cwd = mega-net-erp-cloud checkout): python /path/to/demo_server.py runserver 127.0.0.1:8000 --noreload"""
import os, sys
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
import apps.business_settings.currencies as cur
cur.currency_prefix = lambda code: ""
from django.core.management import execute_from_command_line
execute_from_command_line(["manage.py"] + sys.argv[1:])
