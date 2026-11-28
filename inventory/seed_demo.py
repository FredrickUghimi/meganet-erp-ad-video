"""Creates a fictional business in the REAL Mega-Net ERP Cloud backend (throwaway Postgres database 'inv_demo',
registration switched on only for this local run) and writes sign-in tokens for the capture script to a path
OUTSIDE the repo (TOKEN_OUT: owner, sales-staff, inventory-manager). Random passwords are never stored.
Opening stock is entered the only way the app allows: as a purchase from a supplier.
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

for name, phone in [("Sample Customer A Ltd", "555 0101"), ("Sample Customer B Ltd", "555 0102")]:
    ok(owner.post("/api/v1/customers/", {"name": name, "phone": phone, "email": name.split(" Ltd")[0].lower().replace(" ", ".") + "@demo.example"}, format="json"))
sup = ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier A Ltd", "phone": "555 0111"}, format="json")).data["id"]
ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier B Ltd", "phone": "555 0112"}, format="json"))
# sku, name, price, reorder level, opening stock, unit cost. Demo Widget Extra starts below its reorder level on purpose.
CATALOG = [("DW-S", "Demo Widget Small", "25.00", "10", 40, "12.00"), ("DW-M", "Demo Widget Medium", "40.00", "8", 30, "20.00"),
           ("DW-L", "Demo Widget Large", "60.00", "5", 6, "30.00"), ("DW-X", "Demo Widget Extra", "90.00", "5", 3, "45.00")]
lines = []
for sku, name, price, reorder, qty, cost in CATALOG:
    pid = ok(owner.post("/api/v1/products/", {"item_type": "product", "sku": sku, "name": name, "category": "Widgets", "unit_price": price,
             "track_inventory": True, "reorder_level": reorder}, format="json")).data["id"]
    lines.append({"product": pid, "quantity": str(qty), "unit_cost": cost})
ok(owner.post("/api/v1/products/", {"item_type": "service", "name": "Demo Setup Service", "category": "Services", "unit_price": "120.00"}, format="json"))
ok(owner.post("/api/v1/purchases/", {"supplier": sup, "purchase_date": "2026-11-01", "amount_paid": "0.00", "lines": lines}, format="json"))
open(os.environ["TOKEN_OUT"], "w").write("\n".join([reg.data["token"], sales_tok, stock_tok]) + "\n")
print("seeded; products:", [c[0] for c in CATALOG])
