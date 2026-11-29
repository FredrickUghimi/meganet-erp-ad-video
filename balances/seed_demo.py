"""Customer and Supplier Balances tutorial seed. Creates a fictional business in the REAL Mega-Net ERP Cloud backend
(throwaway Postgres database 'bal_demo', registration switched on only for this local run) and writes sign-in tokens for the
capture script to a path OUTSIDE the repo (TOKEN_OUT: owner, sales-staff, purchasing-staff). Random passwords are never stored.
Story (all through the real API, with real dates; "today" is the organization's own date):
  Customers: A owes a lot, B owes a little, C has paid in full.   Suppliers: A is owed a lot, B a little, C is settled.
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
for email, role, first, last in [("sample.sales@demo.example", "sales_staff", "Sample", "Cashier"), ("sample.buyer@demo.example", "purchasing_staff", "Sample", "Buyer")]:
    ok(owner.post("/api/v1/users/", {"email": email, "password": PW, "role": roles[role], "first_name": first, "last_name": last}, format="json"))
User.objects.filter(email__endswith="@demo.example").update(must_change_password=False)
def login(email, role): return client().post("/api/v1/auth/login/", {"email": email, "password": PW, "role": role}, format="json").data["token"]
sales_tok, buyer_tok = login("sample.sales@demo.example", "sales_staff"), login("sample.buyer@demo.example", "purchasing_staff")

acct = owner.get("/api/v1/bank-accounts/").data["results"][0]
ok(owner.post(f"/api/v1/bank-accounts/{acct['id']}/opening-balance/", {"opening_balance": "10000.00", "opening_balance_date": "2026-10-01"}, format="json"))

cust = {}
for key, name, phone in [("A", "Sample Customer A Ltd", "555 0101"), ("B", "Sample Customer B Ltd", "555 0102"), ("C", "Sample Customer C Ltd", "555 0103")]:
    cust[key] = ok(owner.post("/api/v1/customers/", {"name": name, "phone_number": phone, "email": f"customer.{key.lower()}@demo.example"}, format="json")).data["id"]
sup = {}
for key, name, phone in [("A", "Sample Supplier A Ltd", "555 0111"), ("B", "Sample Supplier B Ltd", "555 0112"), ("C", "Sample Supplier C Ltd", "555 0113")]:
    sup[key] = ok(owner.post("/api/v1/suppliers/", {"name": name, "phone_number": phone, "email": f"supplier.{key.lower()}@demo.example"}, format="json")).data["id"]
pid = {}
for sku, name, price in [("DW-S", "Demo Widget Small", "25.00"), ("DW-M", "Demo Widget Medium", "40.00"), ("DW-L", "Demo Widget Large", "60.00")]:
    pid[sku] = ok(owner.post("/api/v1/products/", {"item_type": "product", "sku": sku, "name": name, "category": "Widgets", "unit_price": price, "track_inventory": True, "reorder_level": "5"}, format="json")).data["id"]

def buy(s, date, sku, qty, cost):
    return ok(owner.post("/api/v1/purchases/", {"supplier": sup[s], "purchase_date": date, "amount_paid": "0.00", "lines": [{"product": pid[sku], "quantity": str(qty), "unit_cost": str(cost)}]}, format="json")).data
def pay_supplier(s, date, amount):
    return ok(owner.post("/api/v1/payments/", {"direction": "to_supplier", "supplier": sup[s], "amount": str(amount), "payment_date": date, "method": "Bank Transfer", "bank_account": acct["id"]}, format="json")).data
def sell(c, date, sku, qty, price, received="0.00"):
    body = {"customer": cust[c], "sale_date": date, "amount_received": received, "lines": [{"product": pid[sku], "quantity": str(qty), "unit_price": str(price)}]}
    if float(received) > 0: body["bank_account"] = acct["id"]
    return ok(owner.post("/api/v1/sales/", body, format="json")).data
def pay_customer(c, date, amount):
    return ok(owner.post("/api/v1/payments/", {"direction": "from_customer", "customer": cust[c], "amount": str(amount), "payment_date": date, "method": "Bank Transfer", "bank_account": acct["id"]}, format="json")).data

# Suppliers (stock comes in first; all bought on credit, paid later in parts)
buy("C", "2026-10-28", "DW-S", 100, 12)      # 1,200.00
buy("A", "2026-10-05", "DW-L", 60, 30)       # 1,800.00
buy("A", "2026-11-14", "DW-M", 40, 20)       #   800.00
buy("B", "2026-11-12", "DW-S", 25, 14)       #   350.00
pay_supplier("C", "2026-11-08", 700); pay_supplier("C", "2026-11-15", 500)   # C settled: 0.00
pay_supplier("A", "2026-11-20", 600)                                          # A owed 2,600 - 600 = 2,000.00
pay_supplier("B", "2026-11-22", 150)                                          # B owed 350 - 150 = 200.00
# Customers
sell("A", "2026-10-12", "DW-L", 25, 60)      # 1,500.00
sell("A", "2026-11-10", "DW-M", 30, 40)      # 1,200.00
sell("B", "2026-11-15", "DW-S", 16, 25)      #   400.00
sell("C", "2026-11-05", "DW-S", 20, 25, received="200.00")   # 500.00, 200 paid at the till
pay_customer("A", "2026-11-20", 500)         # A owes 2,700 - 500 = 2,200.00
pay_customer("B", "2026-11-25", 150)         # B owes 400 - 150 = 250.00
pay_customer("C", "2026-11-12", 300)         # C paid in full: 0.00
open(os.environ["TOKEN_OUT"], "w").write("\n".join([reg.data["token"], sales_tok, buyer_tok]) + "\n")
print("seeded: customers", cust, "suppliers", sup)
