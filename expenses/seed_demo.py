"""Creates a fictional business in the REAL Mega-Net ERP Cloud backend (throwaway Postgres database 'exp_demo',
registration switched on only for this local run) and writes a sign-in token for the capture script to a path
OUTSIDE the repo (TOKEN_OUT: owner, accountant). Random passwords are never stored.
Money comes in the only way the app allows: opening balances on the two payment accounts and one sale.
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
ok(owner.post("/api/v1/users/", {"email": "sample.accountant@demo.example", "password": PW, "role": roles["accountant"], "first_name": "Sample", "last_name": "Accountant"}, format="json"))
User.objects.filter(email__endswith="@demo.example").update(must_change_password=False)
acct_tok = client().post("/api/v1/auth/login/", {"email": "sample.accountant@demo.example", "password": PW, "role": "accountant"}, format="json").data["token"]

# two places the money sits: the primary "Cash in hand" and a bank account
cash = owner.get("/api/v1/bank-accounts/").data["results"][0]
ok(owner.post(f"/api/v1/bank-accounts/{cash['id']}/opening-balance/", {"opening_balance": "800.00", "opening_balance_date": "2026-11-01"}, format="json"))
bank = ok(owner.post("/api/v1/bank-accounts/", {"name": "Sample Bank Current", "opening_balance": "6000.00", "opening_balance_date": "2026-11-01"}, format="json")).data["id"]

cust = ok(owner.post("/api/v1/customers/", {"name": "Sample Customer A Ltd", "phone": "555 0101", "email": "sample.customer.a@demo.example"}, format="json")).data["id"]
ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier A Ltd", "phone": "555 0111"}, format="json"))
svc = ok(owner.post("/api/v1/products/", {"item_type": "service", "name": "Demo Setup Service", "category": "Services", "unit_price": "120.00"}, format="json")).data["id"]
ok(owner.post("/api/v1/sales/", {"customer": cust, "sale_date": "2026-11-06", "amount_received": "3600.00", "bank_account": bank,
   "lines": [{"product": svc, "quantity": "30", "unit_price": "120.00"}]}, format="json"))

cat = {n: ok(owner.post("/api/v1/expense-categories/", {"name": n}, format="json")).data["id"] for n in ("Rent", "Transport", "Utilities", "Supplies")}
# category, amount, date, description, paid from
EXPENSES = [("Rent", "1200.00", "2026-11-02", "Shop rent for November", bank), ("Utilities", "180.00", "2026-11-05", "Electricity and water", bank),
            ("Utilities", "95.00", "2026-11-14", "Internet and phone", bank), ("Transport", "60.00", "2026-11-03", "Delivery van fuel", cash["id"]),
            ("Transport", "45.00", "2026-11-10", "Delivery van fuel", cash["id"]), ("Transport", "38.00", "2026-11-17", "Delivery van fuel", cash["id"]),
            ("Supplies", "140.00", "2026-11-08", "Boxes, Sample Supplier A", bank), ("Supplies", "85.00", "2026-11-19", "Cleaning items", cash["id"])]
for c, amt, d, desc, b in EXPENSES:
    ok(owner.post("/api/v1/expenses/", {"category": cat[c], "amount": amt, "expense_date": d, "description": desc, "bank_account": b}, format="json"))
open(os.environ["TOKEN_OUT"], "w").write("\n".join([reg.data["token"], acct_tok]) + "\n")
print("seeded; expenses:", len(EXPENSES))
