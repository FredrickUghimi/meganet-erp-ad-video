"""Evidence probe for the Supplier Statements tutorial: runs the REAL backend's API (Django test client, throwaway Postgres
database, fictional data) through the statement edge cases and records what the backend actually answered.
usage (from the mega-net-erp-cloud checkout, DATABASE_URL pointing at a throwaway DB):
    PROBE_OUT=/path/evidence/api_probe_statement.json TOKEN_OUT=/path/outside/repo/probe_tokens.txt REGISTRATION_ENABLED=true python3 manage.py shell < probe_statement.py
Nothing here is shown on screen; it backs the risks listed in the report. Passwords are random and never stored."""
import json, os, secrets
from rest_framework.test import APIClient
from apps.accounts.models import User

PW = "Aa1!" + secrets.token_urlsafe(18)
def client(tok=None):
    c = APIClient(HTTP_HOST="localhost")
    if tok: c.credentials(HTTP_AUTHORIZATION=f"Token {tok}")
    return c
def body(r):
    try: return r.data
    except Exception: return r.content.decode()[:200]
LOG = {}
def rec(key, r): LOG[key] = {"status": r.status_code, "body": json.loads(json.dumps(body(r), default=str))}; return r
def ok(r): assert r.status_code in (200, 201), (r.status_code, body(r)); return r

reg = ok(client().post("/api/v1/auth/register/", {"organization_name": "Probe Trading", "email": "owner@probe.example", "password": PW, "first_name": "Sample", "last_name": "Owner"}, format="json"))
owner = client(reg.data["token"])
reg2 = ok(client().post("/api/v1/auth/register/", {"organization_name": "Other Probe Trading", "email": "owner2@probe.example", "password": PW, "first_name": "Other", "last_name": "Owner"}, format="json"))
other = client(reg2.data["token"])
roles = {r["name"]: r["id"] for r in owner.get("/api/v1/roles/").data["results"]}
for role in roles:
    if role == "owner": continue
    ok(owner.post("/api/v1/users/", {"email": f"{role}@probe.example", "password": PW, "role": roles[role], "first_name": "Sample", "last_name": role}, format="json"))
User.objects.filter(email__endswith="@probe.example").update(must_change_password=False)
def login(role): return client(client().post("/api/v1/auth/login/", {"email": f"{role}@probe.example", "password": PW, "role": role}, format="json").data["token"])
FLAGS = ("can_view_accounting", "can_manage_suppliers", "can_manage_purchases", "can_record_payments")
LOG["role_flags"] = {n: {k: v for k, v in owner.get(f"/api/v1/roles/{i}/").data.items() if k in FLAGS} for n, i in roles.items()}

acct = owner.get("/api/v1/bank-accounts/").data["results"][0]["id"]
ok(owner.post(f"/api/v1/bank-accounts/{acct}/opening-balance/", {"opening_balance": "100000.00", "opening_balance_date": "2026-01-01"}, format="json"))
P = ok(owner.post("/api/v1/products/", {"item_type": "product", "sku": "P-1", "name": "Probe Widget", "unit_price": "25.00", "track_inventory": True}, format="json")).data["id"]
def sup(name, **kw): return ok(owner.post("/api/v1/suppliers/", {"name": name, **kw}, format="json")).data["id"]
def buy(s, date, qty, cost, paid="0.00", c=None):
    d = {"supplier": s, "purchase_date": date, "amount_paid": paid, "lines": [{"product": P, "quantity": str(qty), "unit_cost": str(cost)}]}
    if float(paid) > 0: d["bank_account"] = acct
    return (c or owner).post("/api/v1/purchases/", d, format="json")
def pay(s, date, amount, purchase=None):
    d = {"direction": "to_supplier", "supplier": s, "amount": str(amount), "payment_date": date, "method": "Bank Transfer", "bank_account": acct}
    if purchase: d["related_purchase"] = purchase
    return owner.post("/api/v1/payments/", d, format="json")
def ret(purchase, line, qty, date, method="credit_note"):
    d = {"purchase": purchase, "return_date": date, "refund_method": method, "reason": "Damaged", "lines": [{"purchase_line": line, "quantity": str(qty)}]}
    if method == "cash_refund": d["bank_account"] = acct
    return owner.post("/api/v1/purchase-returns/", d, format="json")
def stmt(s, qs="", c=None): return (c or owner).get(f"/api/v1/reports/supplier-statement/?supplier_id={s}{qs}")
def summ(r):
    d = r.data
    if r.status_code != 200: return {"status": r.status_code, "body": json.loads(json.dumps(d, default=str))}
    e = d["entries"]
    return {"status": 200, "range": [str(d["start_date"]), str(d["end_date"])], "opening": d["opening_balance"], "closing": d["closing_balance"], "count": e["count"], "on_this_page": len(e["results"]),
            "next": bool(e["next"]), "lines": [f'{x["date"]} {x["reference"]} | {x["description"]} | dr {x["debit"]} cr {x["credit"]} | bal {x["running_balance"]}' for x in e["results"][:12]]}
def owed(s): return owner.get(f"/api/v1/suppliers/{s}/").data["balance"]
def dash(): d = owner.get("/api/v1/dashboard/overview/").data; return d["payables"]["total_outstanding"]
def payables(as_of=None): d = owner.get("/api/v1/reports/payables/" + (f"?as_of={as_of}" if as_of else "")).data; return {"total": d["total_outstanding"], "rows": {r["supplier_name"]: r["outstanding"] for r in d["suppliers"]}}
TODAY = "2026-11-29"

# 1. no activity
s_empty = sup("Sample Supplier Empty Ltd"); LOG["no_activity"] = {"statement": summ(stmt(s_empty)), "balance": owed(s_empty)}
# 2. story supplier (same shape as the video) + period with an opening balance + boundary dates
s = sup("Sample Supplier A Ltd")
p1 = ok(buy(s, "2026-11-03", 50, 14)).data; ok(pay(s, "2026-11-10", 300)); p2 = ok(buy(s, "2026-11-14", 20, 22)).data
ok(ret(p2["id"], p2["lines"][0]["id"], 5, "2026-11-18")); ok(pay(s, "2026-11-24", 400))
LOG["story"] = {"this_financial_year": summ(stmt(s, "&period=this_financial_year")), "balance": owed(s), "dashboard_money_you_owe": dash(), "payables": payables()}
LOG["api_default_period_is_this_month"] = summ(stmt(s))
LOG["custom_range_with_opening_balance_15_to_29_nov"] = summ(stmt(s, "&start_date=2026-11-15&end_date=2026-11-29"))
LOG["boundary_start_equals_entry_day_14_nov"] = summ(stmt(s, "&start_date=2026-11-14&end_date=2026-11-14"))
LOG["boundary_end_equals_entry_day_10_nov"] = summ(stmt(s, "&start_date=2026-11-01&end_date=2026-11-10"))
LOG["day_before_first_entry_range"] = summ(stmt(s, "&start_date=2026-11-01&end_date=2026-11-02"))
LOG["range_with_no_entries_after_activity"] = summ(stmt(s, "&start_date=2026-11-25&end_date=2026-11-28"))
LOG["period_today"] = summ(stmt(s, "&period=today")); LOG["period_last_month"] = summ(stmt(s, "&period=last_month"))
rec("bad_period", stmt(s, "&period=forever")); rec("only_start_date", stmt(s, "&start_date=2026-11-01")); rec("start_after_end", stmt(s, "&start_date=2026-11-10&end_date=2026-11-01"))
rec("missing_supplier_id", owner.get("/api/v1/reports/supplier-statement/")); rec("unknown_supplier_id", stmt(999999))
LOG["huge_range_1900_to_2200"] = summ(stmt(s, "&start_date=1900-01-01&end_date=2200-12-31"))
# 3. future-dated purchase and payment (the purchases video found a difference of exactly this)
s_fut = sup("Sample Supplier Future Ltd"); ok(buy(s_fut, "2026-11-05", 10, 10)); ok(buy(s_fut, "2026-12-15", 10, 25)); ok(pay(s_fut, "2026-12-20", 50))
LOG["future_dated"] = {"balance_on_supplier_page": owed(s_fut), "statement_this_financial_year_today": summ(stmt(s_fut, "&period=this_financial_year")),
                       "statement_to_31_dec": summ(stmt(s_fut, "&start_date=2026-01-01&end_date=2026-12-31")), "payables_as_of_today": payables().get("rows", {}).get("Sample Supplier Future Ltd"),
                       "payables_as_of_31_dec": payables("2026-12-31")["rows"].get("Sample Supplier Future Ltd"), "dashboard_money_you_owe_total": dash(), "payables_total_today": payables()["total"]}
# 4. overpaid supplier (negative balance)
s_over = sup("Sample Supplier Overpaid Ltd"); ok(buy(s_over, "2026-11-02", 10, 10)); r = pay(s_over, "2026-11-20", 250); rec("overpay_payment", r)
LOG["overpaid"] = {"balance_on_supplier_page": owed(s_over), "statement": summ(stmt(s_over, "&period=this_financial_year")), "payables_rows": payables()["rows"].get("Sample Supplier Overpaid Ltd", "absent from Payables"),
                   "payables_total": payables()["total"], "dashboard_money_you_owe": dash()}
# 5. deactivated supplier
ok(owner.patch(f"/api/v1/suppliers/{s_over}/", {"is_active": False}, format="json"))
LOG["deactivated"] = {"statement": summ(stmt(s_over, "&period=this_financial_year")), "listed_in_all": s_over in [x["id"] for x in owner.get("/api/v1/suppliers/?page_size=100").data["results"]],
                      "listed_with_is_active_true": s_over in [x["id"] for x in owner.get("/api/v1/suppliers/?is_active=true&page_size=100").data["results"]], "balance_still_shown": owed(s_over)}
# 6. what is NOT on the statement: paid in full at purchase, part-paid at purchase, cash-refunded return, payment linked to a purchase
s_mix = sup("Sample Supplier Mixed Ltd"); a = ok(buy(s_mix, "2026-11-02", 10, 10, paid="100.00")).data; b = ok(buy(s_mix, "2026-11-03", 10, 10, paid="40.00")).data
c_ = ok(buy(s_mix, "2026-11-04", 10, 10)).data; ok(ret(c_["id"], c_["lines"][0]["id"], 2, "2026-11-05", method="cash_refund")); ok(pay(s_mix, "2026-11-06", 30, purchase=c_["id"]))
LOG["not_on_statement"] = {"purchases": {"paid_in_full_total": a["total_amount"], "part_paid_total": b["total_amount"], "part_paid_paid": b["amount_paid"], "unpaid_total": c_["total_amount"]},
                           "statement": summ(stmt(s_mix, "&period=this_financial_year")), "balance": owed(s_mix)}
# 7. rounding
s_rnd = sup("Sample Supplier Rounding Ltd"); ok(buy(s_rnd, "2026-11-02", "3.00", "0.33")); ok(buy(s_rnd, "2026-11-03", "0.33", "3.33")); ok(pay(s_rnd, "2026-11-04", "0.10"))
LOG["rounding"] = {"statement": summ(stmt(s_rnd, "&period=this_financial_year")), "balance": owed(s_rnd)}
# 8. same-day ordering
s_day = sup("Sample Supplier SameDay Ltd"); ok(pay(s_day, "2026-11-10", 5)); ok(buy(s_day, "2026-11-10", 1, 20))
LOG["same_day_payment_recorded_first"] = summ(stmt(s_day, "&period=this_financial_year"))
# 9. long list
s_long = sup("Sample Supplier Long Ltd")
for i in range(230): ok(buy(s_long, f"2026-{1 + (i % 11):02d}-{1 + (i % 27):02d}", 1, "1.00"))
LOG["long_list"] = {"default_page": summ(stmt(s_long, "&period=this_financial_year")), "page_size_200": summ(stmt(s_long, "&period=this_financial_year&page_size=200")), "page_size_500": summ(stmt(s_long, "&period=this_financial_year&page_size=500")),
                    "page_2_of_default": summ(stmt(s_long, "&period=this_financial_year&page=2")), "balance": owed(s_long)}
# 10. roles
LOG["role_access"] = {}
for role in roles:
    c = owner if role == "owner" else login(role)
    LOG["role_access"][role] = {"statement": stmt(s, "&period=this_financial_year", c=c).status_code, "customer_statement_endpoint": c.get(f"/api/v1/reports/customer-statement/?customer_id=1").status_code,
                                "supplier_page_api": c.get(f"/api/v1/suppliers/{s}/").status_code, "payables_report": c.get("/api/v1/reports/payables/").status_code,
                                "dashboard_payables_visible": c.get("/api/v1/dashboard/overview/").data.get("payables") is not None}
LOG["unauthenticated_statement"] = client().get(f"/api/v1/reports/supplier-statement/?supplier_id={s}").status_code
# 11. tenant isolation
LOG["other_org_asks_for_this_supplier"] = {"status": stmt(s, "", c=other).status_code}
# 12. customer statement + read-only
cust = ok(owner.post("/api/v1/customers/", {"name": "Sample Customer A Ltd"}, format="json")).data["id"]
LOG["customer_statement"] = {"status": owner.get(f"/api/v1/reports/customer-statement/?customer_id={cust}&period=this_financial_year").status_code, "keys": sorted(owner.get(f"/api/v1/reports/customer-statement/?customer_id={cust}").data.keys())}
LOG["statement_is_read_only_methods"] = {m: getattr(owner, m)(f"/api/v1/reports/supplier-statement/?supplier_id={s}", {}, format="json").status_code for m in ("post", "put", "patch", "delete")}
LOG["export_style_endpoints"] = {suffix: owner.get(f"/api/v1/reports/supplier-statement/{suffix}?supplier_id={s}").status_code for suffix in ("pdf/", "csv/", "export/", "send/", "email/")}
LOG["export_by_format_param"] = {fmt: [owner.get(f"/api/v1/reports/supplier-statement/?supplier_id={s}&format={fmt}")["Content-Type"]] for fmt in ("csv", "pdf")}
# 13. audit trail
before = owner.get("/api/v1/audit-logs/?page_size=200").data["count"]; stmt(s); stmt(s, "&period=this_financial_year"); after = owner.get("/api/v1/audit-logs/?page_size=200").data["count"]
LOG["audit"] = {"rows_before_viewing_statements": before, "rows_after_viewing_two_statements": after,
                "actions_present": sorted({e["action"] for e in owner.get("/api/v1/audit-logs/?page_size=200").data["results"]})}
open(os.environ["TOKEN_OUT"], "w").write(reg.data["token"] + "\n" + str(s_long) + "\n" + str(s_over) + "\n")
open(os.environ["PROBE_OUT"], "w").write(json.dumps(LOG, indent=1, default=str)); print("wrote", os.environ["PROBE_OUT"])
