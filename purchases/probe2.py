"""Second probe (same rules as probe.py): paying a supplier more than is owed when the account has plenty of money,
zero/negative/future-dated payments, and what the Payables report / supplier balance do. Writes PROBE_OUT."""
import json, os, secrets
from rest_framework.test import APIClient
PW = "Aa1!" + secrets.token_urlsafe(18); LOG = {}
def client(tok=None):
    c = APIClient(HTTP_HOST="localhost")
    if tok: c.credentials(HTTP_AUTHORIZATION=f"Token {tok}")
    return c
def ok(r): assert r.status_code in (200, 201), (r.status_code, r.data); return r
def rec(k, r): LOG[k] = {"status": r.status_code, "body": json.loads(json.dumps(getattr(r, "data", None), default=str))}; return r
reg = ok(client().post("/api/v1/auth/register/", {"organization_name": "Probe Two", "email": "owner@probe2.example", "password": PW, "first_name": "Sample", "last_name": "Owner"}, format="json"))
o = client(reg.data["token"]); acc = o.get("/api/v1/bank-accounts/").data["results"][0]["id"]
ok(o.post(f"/api/v1/bank-accounts/{acc}/opening-balance/", {"opening_balance": "10000.00", "opening_balance_date": "2026-11-01"}, format="json"))
s = ok(o.post("/api/v1/suppliers/", {"name": "Sample Supplier A Ltd"}, format="json")).data["id"]
p = ok(o.post("/api/v1/products/", {"item_type": "product", "sku": "P-1", "name": "Probe Widget", "unit_price": "25.00", "track_inventory": True}, format="json")).data["id"]
b = ok(o.post("/api/v1/purchases/", {"supplier": s, "purchase_date": "2026-11-02", "amount_paid": "0.00", "lines": [{"product": p, "quantity": "10", "unit_cost": "10.00"}]}, format="json")).data
def owed(): return o.get(f"/api/v1/suppliers/{s}/").data["balance"]
def cash(): return o.get("/api/v1/bank-accounts/").data["results"][0]["current_balance"]
def pay(amount, **kw): return o.post("/api/v1/payments/", {"direction": "to_supplier", "supplier": s, "amount": str(amount), "payment_date": kw.pop("date", "2026-11-03"), "method": "Cash", "bank_account": acc, **kw}, format="json")
LOG["start"] = {"owed": owed(), "cash": cash()}
rec("pay_zero", pay(0)); rec("pay_negative", pay(-5))
r = rec("overpay_on_account_250_when_100_owed", pay(250)); LOG["after_overpay"] = {"owed": owed(), "cash": cash(), "payables_report": o.get("/api/v1/reports/payables/").data["total_outstanding"], "payables_rows": o.get("/api/v1/reports/payables/").data["suppliers"], "dashboard_payables": o.get("/api/v1/dashboard/overview/").data["payables"]["total_outstanding"]}
rec("linked_exact_remaining_after_overpay", pay(100, related_purchase=b["id"]))
rec("future_dated_payment_2030", pay(5, date="2030-01-01")); LOG["after_future_payment"] = {"owed": owed(), "cash_today": cash()}
rec("pay_without_bank_account_when_two_accounts", None) if False else None
ok(o.post("/api/v1/bank-accounts/", {"name": "Second Account", "bank_name": "Sample Bank"}, format="json"))
r = o.post("/api/v1/payments/", {"direction": "to_supplier", "supplier": s, "amount": "1", "payment_date": "2026-11-03", "method": "Cash"}, format="json"); rec("pay_no_account_two_accounts_exist", r)
r = o.post("/api/v1/purchases/", {"supplier": s, "purchase_date": "2026-11-02", "amount_paid": "5.00", "lines": [{"product": p, "quantity": "1", "unit_cost": "5.00"}]}, format="json"); rec("buy_paid_now_no_account_two_accounts", r)
st = o.get(f"/api/v1/reports/supplier-statement/?supplier_id={s}&period=this_financial_year").data
LOG["statement_entry_keys"] = sorted(st["entries"]["results"][0].keys()) if st["entries"]["results"] else None
LOG["statement_rows"] = [{k: e.get(k) for k in st["entries"]["results"][0].keys() if k in ("date", "description", "debit", "credit", "running_balance", "balance")} for e in st["entries"]["results"]]
LOG["statement_closing"] = st["closing_balance"]
open(os.environ["PROBE_OUT"], "w").write(json.dumps(LOG, indent=1, default=str)); print("ok")
