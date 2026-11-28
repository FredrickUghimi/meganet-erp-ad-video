"""Creates a fictional business in the REAL Mega-Net ERP Cloud backend (throwaway Postgres database
'import_demo', registration switched on only for this local run) and writes a sign-in token for the
capture script to a path OUTSIDE the repo (TOKEN_OUT). The random password is never stored.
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

reg = ok(client().post("/api/v1/auth/register/", {"organization_name": "Demo Trading Company", "email": "owner@demo.example",
        "password": PW, "first_name": "Sample", "last_name": "Owner"}, format="json"))
owner = client(reg.data["token"])
ok(owner.patch("/api/v1/business-settings/", {"currency_code": "USD", "timezone": "UTC", "address": "12 Sample Street"}, format="json"))
roles = {r["name"]: r["id"] for r in owner.get("/api/v1/roles/").data["results"]}
ok(owner.post("/api/v1/users/", {"email": "sample.user.a@demo.example", "password": PW, "role": roles["staff"], "first_name": "Sample", "last_name": "User A"}, format="json"))
User.objects.filter(email__endswith="@demo.example").update(must_change_password=False)
staff_tok = client().post("/api/v1/auth/login/", {"email": "sample.user.a@demo.example", "password": PW, "role": "staff"}, format="json").data["token"]
open(os.environ["TOKEN_OUT"], "w").write(reg.data["token"] + "\n" + staff_tok + "\n")
print("seeded; roles:", sorted(roles))
