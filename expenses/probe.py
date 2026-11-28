"""Evidence probe: runs the REAL backend's API (Django test client, throwaway Postgres database, fictional data) through
the Expenses edge cases the tutorial must not get wrong, and writes what the backend actually answered.
usage (from the mega-net-erp-cloud checkout, DATABASE_URL pointing at a throwaway DB):
    PROBE_OUT=/path/evidence/api_probe.json REGISTRATION_ENABLED=true python3 manage.py shell < probe.py
Nothing here is shown on screen; it backs the claims the video makes and the risks listed in the report."""
import json, os, secrets
from rest_framework.test import APIClient
from apps.accounts.models import User

PW = "Aa1!" + secrets.token_urlsafe(18)
def client(tok=None):
    c = APIClient(HTTP_HOST="localhost")
    if tok: c.credentials(HTTP_AUTHORIZATION=f"Token {tok}")
    return c
def body(r):
    try: return json.loads(json.dumps(r.data, default=str))
    except Exception: return r.content.decode()[:300]
LOG = {}
def rec(key, r): LOG[key] = {"status": r.status_code, "body": body(r)}; return r
def ok(r): assert r.status_code in (200, 201), (r.status_code, body(r)); return r

reg = ok(client().post("/api/v1/auth/register/", {"organization_name": "Probe Trading", "email": "owner@probe.example", "password": PW, "first_name": "Sample", "last_name": "Owner"}, format="json"))
owner = client(reg.data["token"])
roles = {r["name"]: r["id"] for r in owner.get("/api/v1/roles/").data["results"]}
LOG["role_flags_default"] = {n: {k: v for k, v in owner.get(f"/api/v1/roles/{i}/").data.items() if k in ("can_manage_expenses", "can_view_accounting", "can_manage_accounting")} for n, i in roles.items()}
for email, role in [("acct@probe.example", "accountant"), ("plain@probe.example", "staff"), ("cashier@probe.example", "sales_staff")]:
    ok(owner.post("/api/v1/users/", {"email": email, "password": PW, "role": roles[role], "first_name": "Sample", "last_name": role}, format="json"))
User.objects.filter(email__endswith="@probe.example").update(must_change_password=False)
def login(email, role): return client(client().post("/api/v1/auth/login/", {"email": email, "password": PW, "role": role}, format="json").data["token"])
acct, plain, cashier = login("acct@probe.example", "accountant"), login("plain@probe.example", "staff"), login("cashier@probe.example", "sales_staff")

LOG["bank_accounts_at_registration"] = [{"name": b["name"], "balance": b.get("balance")} for b in owner.get("/api/v1/bank-accounts/").data["results"]]
LOG["expense_categories_at_registration"] = owner.get("/api/v1/expense-categories/").data
cat = {}
for n in ("Rent", "Transport", "Utilities", "Supplies"):
    cat[n] = ok(owner.post("/api/v1/expense-categories/", {"name": n}, format="json")).data["id"]
rec("category_duplicate_name", owner.post("/api/v1/expense-categories/", {"name": "Rent"}, format="json"))
rec("category_rename_patch", owner.patch(f"/api/v1/expense-categories/{cat['Supplies']}/", {"name": "Office Supplies"}, format="json"))
rec("category_delete", owner.delete(f"/api/v1/expense-categories/{cat['Supplies']}/"))
bank_a = owner.get("/api/v1/bank-accounts/").data["results"][0]["id"]
bank_b = ok(owner.post("/api/v1/bank-accounts/", {"name": "Sample Bank Current", "opening_balance": "1000.00", "opening_balance_date": "2026-11-01"}, format="json")).data["id"]
def bal(b): return [x for x in owner.get("/api/v1/bank-accounts/").data["results"] if x["id"] == b][0].get("balance")
def cash(): return {a["name"]: a["balance"] for a in owner.get("/api/v1/dashboard/overview/").data["cash_position"]["accounts"]}
def exp(c, **kw):
    d = {"category": cat["Rent"], "amount": "100.00", "expense_date": "2026-11-10", "bank_account": bank_b}; d.update(kw)
    return c.post("/api/v1/expenses/", d, format="json")

LOG["balance_before"] = bal(bank_b)
r = rec("expense_ok", exp(owner, description="November shop rent", amount="250.00")); LOG["balance_after_250"] = bal(bank_b)
eid = r.data["id"]
# fields the front end/API does NOT have: sent anyway, are they stored?
r2 = rec("expense_with_unknown_fields", exp(owner, amount="10.00", supplier=1, payment_method="card", reference="INV-77", tax="5.00", attachment="x", paid=False))
LOG["unknown_fields_in_response"] = sorted(r2.data.keys()) if r2.status_code == 201 else None
# validation edge cases
rec("amount_zero", exp(owner, amount="0"))
rec("amount_negative", exp(owner, amount="-50.00"))
rec("amount_missing_decimals", exp(owner, amount="12.345"))
rec("amount_huge", exp(owner, amount="99999999999999.00"))
rec("amount_huge_but_valid_shape_insufficient", exp(owner, amount="999999999999.99"))
rec("no_description", exp(owner, amount="1.00", description=""))
rec("future_date", exp(owner, amount="20.00", expense_date="2027-03-15"))
LOG["future_date_effect"] = {"balance_after_future_expense": bal(bank_b), "dashboard_cash_today": cash()}
rec("very_old_date", exp(owner, amount="5.00", expense_date="1990-01-01"))
rec("bad_date", exp(owner, expense_date="not-a-date"))
# several accounts and no bank_account named
rec("no_bank_account_two_active", exp(owner, bank_account=None, amount="1.00"))
r = owner.post("/api/v1/expenses/", {"category": cat["Rent"], "amount": "1.00", "expense_date": "2026-11-10"}, format="json"); rec("bank_account_omitted_two_active", r)
# insufficient funds
rec("insufficient_funds", exp(owner, amount="100000.00")); LOG["balance_after_refused"] = bal(bank_b)
# immutability
rec("expense_patch", owner.patch(f"/api/v1/expenses/{eid}/", {"amount": "1.00"}, format="json"))
rec("expense_put", owner.put(f"/api/v1/expenses/{eid}/", {"amount": "1.00"}, format="json"))
rec("expense_delete", owner.delete(f"/api/v1/expenses/{eid}/"))
je = [j for j in owner.get("/api/v1/journal-entries/?page_size=100").data["results"] if j.get("reference") == f"EXPENSE-{eid}"]
LOG["expense_journal_entry_found"] = bool(je)
if je: rec("reverse_expense_entry", owner.post(f"/api/v1/journal-entries/{je[0]['id']}/reverse/", {}, format="json"))
# inactive category
rec("deactivate_category", owner.patch(f"/api/v1/expense-categories/{cat['Transport']}/", {"is_active": False}, format="json"))
rec("expense_in_inactive_category", exp(owner, category=cat["Transport"], amount="3.00"))
ok(owner.patch(f"/api/v1/expense-categories/{cat['Transport']}/", {"is_active": True}, format="json"))
# a category deactivated after it already has expenses
ok(exp(owner, category=cat["Utilities"], amount="40.00", expense_date="2026-10-20")); ok(exp(owner, category=cat["Utilities"], amount="35.00", expense_date="2026-11-12"))
ok(owner.patch(f"/api/v1/expense-categories/{cat['Utilities']}/", {"is_active": False}, format="json"))
rep = owner.get("/api/v1/reports/expenses/?start_date=2026-10-01&end_date=2026-11-30").data
LOG["report_after_category_deactivated"] = [{"name": c["name"], "amount": c["amount"]} for c in rep["categories"]]
LOG["expenses_list_after_deactivate"] = [(e["category_name"], e["amount"]) for e in owner.get("/api/v1/expenses/").data["results"] if e["category_name"] == "Utilities"]
LOG["active_category_filter_lists"] = [c["name"] for c in owner.get("/api/v1/expense-categories/?is_active=true").data["results"]]
ok(owner.patch(f"/api/v1/expense-categories/{cat['Utilities']}/", {"is_active": True}, format="json"))
# editing history after reporting: a back-dated expense changes an already-reported period
before = owner.get("/api/v1/reports/expenses/?start_date=2026-10-01&end_date=2026-10-31").data["total_amount"]
ok(exp(owner, category=cat["Rent"], amount="60.00", expense_date="2026-10-05"))
after = owner.get("/api/v1/reports/expenses/?start_date=2026-10-01&end_date=2026-10-31").data["total_amount"]
LOG["backdate_into_reported_month"] = {"october_before": before, "october_after": after}
# report shape, P&L and Cash Flow for the same period
rep = owner.get("/api/v1/reports/expenses/?start_date=2026-11-01&end_date=2026-11-30").data
LOG["expense_report_keys"] = sorted(rep.keys()); LOG["expense_report_category_keys"] = sorted(rep["categories"][0].keys()); LOG["expense_report_nov"] = rep
pnl = owner.get("/api/v1/reports/profit-and-loss/?start_date=2026-11-01&end_date=2026-11-30").data
LOG["pnl_nov_expenses"] = {"lines": pnl["expenses"], "total_expenses": pnl["total_expenses"], "net_profit": pnl["net_profit"]}
cf = owner.get("/api/v1/reports/cash-flow/?start_date=2026-11-01&end_date=2026-11-30").data
LOG["cashflow_nov_cash_out"] = cf["cash_out"]; LOG["cashflow_nov_total_out"] = cf["total_cash_out"]
LOG["report_params_supported"] = {"group_by_supplier": owner.get("/api/v1/reports/expenses/?group_by=supplier&start_date=2026-11-01&end_date=2026-11-30").status_code}
rec("report_period_this_month_includes_future_dated", owner.get("/api/v1/reports/expenses/?period=this_month"))
# permissions
for name, c in (("accountant", acct), ("staff", plain), ("sales_staff", cashier)):
    LOG[f"perm_{name}"] = {"list_expenses": c.get("/api/v1/expenses/").status_code, "create_expense": exp(c, amount="1.00").status_code,
        "categories": c.get("/api/v1/expense-categories/").status_code, "expense_report": c.get("/api/v1/reports/expenses/").status_code, "pnl": c.get("/api/v1/reports/profit-and-loss/").status_code}
# dashboard
d = owner.get("/api/v1/dashboard/overview/").data
LOG["dashboard_keys"] = sorted(d.keys()); LOG["dashboard_profit_summary"] = d["profit_summary"]
LOG["dashboard_recent_expense_rows"] = [t for t in d["recent_transactions"] if t["type"] == "expense"][:3]
LOG["notifications_kinds"] = sorted({n["kind"] for n in owner.get("/api/v1/notifications/").data["notifications"]})
# audit
LOG["audit_actions"] = [(e["action"], e.get("metadata")) for e in owner.get("/api/v1/audit-logs/?page_size=100").data["results"] if e["action"].startswith("expense")][:8]
# sentinel: unusual-entry check on a history that has one very large expense
for i in range(12): ok(exp(owner, category=cat["Rent"], amount=f"{20 + i}.00", expense_date="2026-11-03", description=f"small {i}"))
ok(owner.post("/api/v1/bank-accounts/", {"name": "Sample Big Account", "opening_balance": "50000.00", "opening_balance_date": "2026-11-01"}, format="json"))
big = [b for b in owner.get("/api/v1/bank-accounts/").data["results"] if b["name"] == "Sample Big Account"][0]["id"]
ok(exp(owner, bank_account=big, amount="20000.00", description="one very large expense", expense_date="2026-11-20"))
scan = owner.post("/api/v1/business-sentinel/scan/", {}, format="json")
LOG["sentinel_scan_status"] = scan.status_code
LOG["sentinel_findings"] = [{"check": f.get("check_type"), "summary": f["summary"][:230]} for f in scan.data["findings"] if f.get("check_type") == "unusual_journal_entry"][:8]
LOG["sentinel_finding_checks"] = sorted({f.get("check_type") for f in scan.data["findings"]})
LOG["sentinel_expense_specific_check_exists"] = False  # see apps/business_sentinel/checks.py: only generic journal-entry check
json.dump(LOG, open(os.environ["PROBE_OUT"], "w"), indent=1, default=str)
print("probe written", len(LOG), "keys")
