"""Creates a fictional business in the REAL Mega-Net ERP Cloud backend (throwaway Postgres database 'pur_demo',
registration switched on only for this local run) and writes sign-in tokens for the capture script to a path
OUTSIDE the repo (TOKEN_OUT: owner, purchasing-staff, sales-staff). Random passwords are never stored.
Starting position: 5,000 in "Cash in hand", two existing suppliers, four products that already hold stock
(entered the only way the app allows: as a purchase, paid in full), nothing owed to anyone.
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
ok(owner.patch("/api/v1/business-settings/", {"currency_code": "USD", "timezone": "UTC", "address": "12 Sample Street", "phone_number": "555 0100"}, format="json"))
roles = {r["name"]: r["id"] for r in owner.get("/api/v1/roles/").data["results"]}
for email, role, first, last in [("sample.buyer@demo.example", "purchasing_staff", "Sample", "Buyer"), ("sample.sales@demo.example", "sales_staff", "Sample", "Cashier")]:
    ok(owner.post("/api/v1/users/", {"email": email, "password": PW, "role": roles[role], "first_name": first, "last_name": last}, format="json"))
User.objects.filter(email__endswith="@demo.example").update(must_change_password=False)
def login(email, role): return client().post("/api/v1/auth/login/", {"email": email, "password": PW, "role": role}, format="json").data["token"]
buyer_tok, sales_tok = login("sample.buyer@demo.example", "purchasing_staff"), login("sample.sales@demo.example", "sales_staff")

# 5,000 in the primary cash account, as of the start of the month
acct = owner.get("/api/v1/bank-accounts/").data["results"][0]
ok(owner.post(f"/api/v1/bank-accounts/{acct['id']}/opening-balance/", {"opening_balance": "5000.00", "opening_balance_date": "2026-11-01"}, format="json"))

sup_b = ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier B Ltd", "phone_number": "555 0112"}, format="json")).data["id"]
ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier C Ltd", "phone_number": "555 0113"}, format="json"))
# sku, name, price, opening stock, opening unit cost
CATALOG = [("DW-S", "Demo Widget Small", "25.00", 40, "12.00"), ("DW-M", "Demo Widget Medium", "40.00", 30, "20.00"),
           ("DW-L", "Demo Widget Large", "60.00", 20, "30.00")]
lines = []
for sku, name, price, qty, cost in CATALOG:
    pid = ok(owner.post("/api/v1/products/", {"item_type": "product", "sku": sku, "name": name, "category": "Widgets", "unit_price": price,
             "track_inventory": True, "reorder_level": "5"}, format="json")).data["id"]
    lines.append({"product": pid, "quantity": str(qty), "unit_cost": cost})
# opening stock bought from Supplier B on 1 Nov, 40x12 + 30x20 + 20x30 = 1,680, paid in full from Cash in hand
ok(owner.post("/api/v1/purchases/", {"supplier": sup_b, "purchase_date": "2026-11-01", "amount_paid": "1680.00", "bank_account": acct["id"], "lines": lines}, format="json"))
open(os.environ["TOKEN_OUT"], "w").write("\n".join([reg.data["token"], buyer_tok, sales_tok]) + "\n")
print("seeded; cash account", acct["id"], acct["name"])
