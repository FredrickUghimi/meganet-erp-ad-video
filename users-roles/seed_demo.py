"""Creates a fictional business in the REAL Mega-Net ERP Cloud backend (throwaway Postgres database 'users_demo',
registration switched on only for this local run) and writes sign-in tokens for the capture script to a path
OUTSIDE the repo (TOKEN_OUT: owner, cashier, admin). One random password is used for every demo login and is never stored or shown.
usage (from the mega-net-erp-cloud checkout, env DATABASE_URL pointing at the throwaway DB):
    TOKEN_OUT=/path/outside/repo/token.txt REGISTRATION_ENABLED=true python3 manage.py shell < seed_demo.py"""
import os, secrets
from rest_framework.test import APIClient
from apps.accounts.models import User

PW = "Aa1!" + secrets.token_urlsafe(18)
def client(tok=None):
    c = APIClient(HTTP_HOST="localhost")
    if tok: c.credentials(HTTP_AUTHORIZATION=f"Token {tok}")
    return c
def ok(r, *codes):
    assert r.status_code in (codes or (200, 201)), (r.status_code, getattr(r, "data", r.content)); return r

reg = ok(client().post("/api/v1/auth/register/", {"organization_name": "Demo Trading Company", "email": "owner@sample.example",
        "password": PW, "first_name": "Sample", "last_name": "Owner"}, format="json"))
owner = client(reg.data["token"])
ok(owner.patch("/api/v1/business-settings/", {"currency_code": "USD", "timezone": "UTC", "address": "12 Sample Street", "phone_number": "555 0100"}, format="json"))
roles = {r["name"]: r["id"] for r in owner.get("/api/v1/roles/").data["results"]}
for email, role, first, last in [("cashier@sample.example", "sales_staff", "Sample", "Cashier"),
                                 ("accounts@sample.example", "accountant", "Sample", "Accountant"),
                                 ("stores@sample.example", "inventory_manager", "Sample", "Storekeeper"),
                                 ("leaver@sample.example", "sales_staff", "Sample", "Leaver"),
                                 ("admin@sample.example", "admin", "Sample", "Admin")]:
    ok(owner.post("/api/v1/users/", {"email": email, "password": PW, "role": roles[role], "first_name": first, "last_name": last}, format="json"))
User.objects.filter(email__endswith="@sample.example").update(must_change_password=False)
def login(email, role): return client().post("/api/v1/auth/login/", {"email": email, "password": PW, "role": role}, format="json").data["token"]
open(os.environ["TOKEN_OUT"], "w").write("\n".join([reg.data["token"], login("cashier@sample.example", "sales_staff"), login("admin@sample.example", "admin")]) + "\n")
print("seeded")
