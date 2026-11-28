"""Creates a fictional business in the REAL Mega-Net ERP Cloud backend (throwaway Postgres database
'qip_demo', registration switched on only for this local run) and writes sign-in tokens for the capture
script to a path OUTSIDE the repo (TOKEN_OUT: owner, sales-staff, inventory-manager). Random passwords are never stored.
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
for email, role, first, last in [("sample.sales@demo.example", "sales_staff", "Sample", "Cashier"), ("sample.stock@demo.example", "inventory_manager", "Sample", "Stock")]:
    ok(owner.post("/api/v1/users/", {"email": email, "password": PW, "role": roles[role], "first_name": first, "last_name": last}, format="json"))
User.objects.filter(email__endswith="@demo.example").update(must_change_password=False)
def login(email, role): return client().post("/api/v1/auth/login/", {"email": email, "password": PW, "role": role}, format="json").data["token"]
sales_tok, stock_tok = login("sample.sales@demo.example", "sales_staff"), login("sample.stock@demo.example", "inventory_manager")

# registration already creates one "Cash in hand" account, so "Received into" has a single obvious choice
# fictional customers (neutral 555 numbers). Customer A is the one in the video.
for name, phone in [("Sample Customer A Ltd", "555 0101"), ("Sample Customer B Ltd", "555 0102"), ("Sample Customer C Ltd", "555 0103")]:
    ok(owner.post("/api/v1/customers/", {"name": name, "phone": phone, "email": name.split(" Ltd")[0].lower().replace(" ", ".") + "@demo.example"}, format="json"))
# products: two stock items and one service
prods = {}
for sku, name, price, track, kind in [("DW-S", "Demo Widget Small", "25.00", True, "product"), ("DW-L", "Demo Widget Large", "60.00", True, "product"), ("DS-1", "Demo Setup Service", "120.00", False, "service")]:
    body = {"item_type": kind, "sku": sku, "name": name, "unit_price": price, "track_inventory": track, "reorder_level": "5" if track else "0"}
    prods[sku] = ok(owner.post("/api/v1/products/", body, format="json")).data["id"]
sup = ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier Ltd"}, format="json")).data["id"]
ok(owner.post("/api/v1/purchases/", {"supplier": sup, "purchase_date": "2026-11-01", "amount_paid": "0.00",
    "lines": [{"product": prods["DW-S"], "quantity": "100", "unit_cost": "12.00"}, {"product": prods["DW-L"], "quantity": "50", "unit_cost": "30.00"}]}, format="json"))
open(os.environ["TOKEN_OUT"], "w").write("\n".join([reg.data["token"], sales_tok, stock_tok]) + "\n")
print("seeded; roles:", sorted(roles), "products:", prods)
