"""Balances probe: what the REAL backend answers in every place a customer/supplier balance is shown, for the situations the tutorial
must not get wrong. Run with manage.py shell on a THROWAWAY database (bal_probe), registration on; writes evidence/api_probe_balances.json.
Each scenario registers its own fictional organization so the numbers stay clean. Passwords are random per run and never stored.
usage: PROBE_OUT=<path>/api_probe_balances.json REGISTRATION_ENABLED=true python3 manage.py shell < probe_balances.py"""
import os, json, secrets, datetime
from decimal import Decimal
from rest_framework.test import APIClient
from apps.accounts.models import User

# probe-only: this throwaway shell process switches the auth throttles off (the same switch the test runner uses); no app code is changed
from django.conf import settings as _s; _s.DISABLE_AUTH_THROTTLES = True
PW = "Aa1!" + secrets.token_urlsafe(18)
TODAY = datetime.date(2026, 11, 29)
def d(n): return (TODAY + datetime.timedelta(days=n)).isoformat()
def client(tok=None):
    c = APIClient(HTTP_HOST="localhost")
    if tok: c.credentials(HTTP_AUTHORIZATION=f"Token {tok}")
    return c
def ok(r, *codes):
    assert r.status_code in (codes or (200, 201)), (r.status_code, getattr(r, "data", r.content)); return r
N = [0]
class Org:
    def __init__(self, tag):
        N[0] += 1; self.tag = tag
        reg = ok(client().post("/api/v1/auth/register/", {"organization_name": f"Probe {tag}", "email": f"owner{N[0]}@probe.example", "password": PW, "first_name": "P", "last_name": "O"}, format="json"))
        self.c = client(reg.data["token"]); self.tok = reg.data["token"]
        ok(self.c.patch("/api/v1/business-settings/", {"currency_code": "USD", "timezone": "UTC"}, format="json"))
        self.acct = self.c.get("/api/v1/bank-accounts/").data["results"][0]["id"]
        ok(self.c.post(f"/api/v1/bank-accounts/{self.acct}/opening-balance/", {"opening_balance": "50000.00", "opening_balance_date": "2026-01-01"}, format="json"))
        self.prod = ok(self.c.post("/api/v1/products/", {"item_type": "product", "sku": "P1", "name": "Probe Item", "unit_price": "10.00", "track_inventory": True, "reorder_level": "1"}, format="json")).data["id"]
        stock = ok(self.c.post("/api/v1/suppliers/", {"name": "Stock Starter Ltd"}, format="json")).data["id"]
        ok(self.c.post("/api/v1/purchases/", {"supplier": stock, "purchase_date": "2026-01-02", "amount_paid": "100.00", "bank_account": self.acct, "lines": [{"product": self.prod, "quantity": "10000", "unit_cost": "0.01"}]}, format="json"))
        self.n = 0
    def mk(self, kind, name):
        self.n += 1
        return ok(self.c.post(f"/api/v1/{kind}/", {"name": name, "phone_number": f"555 {1000 + self.n}"}, format="json")).data["id"]
    def buy(self, sup, date, amount, paid="0.00"):
        body = {"supplier": sup, "purchase_date": date, "amount_paid": paid, "lines": [{"product": self.prod, "quantity": "1", "unit_cost": str(amount)}]}
        if float(paid) > 0: body["bank_account"] = self.acct
        return ok(self.c.post("/api/v1/purchases/", body, format="json")).data
    def sell(self, cust, date, amount, paid="0.00", qty="1"):
        body = {"customer": cust, "sale_date": date, "amount_received": paid, "lines": [{"product": self.prod, "quantity": qty, "unit_price": str(amount)}]}
        if float(paid) > 0: body["bank_account"] = self.acct
        return ok(self.c.post("/api/v1/sales/", body, format="json")).data
    def pay_sup(self, sup, date, amount, purchase=None):
        b = {"direction": "to_supplier", "supplier": sup, "amount": str(amount), "payment_date": date, "method": "Bank Transfer", "bank_account": self.acct}
        if purchase: b["related_purchase"] = purchase
        return ok(self.c.post("/api/v1/payments/", b, format="json")).data
    def pay_cust(self, cust, date, amount, sale=None):
        b = {"direction": "from_customer", "customer": cust, "amount": str(amount), "payment_date": date, "method": "Bank Transfer", "bank_account": self.acct}
        if sale: b["related_sale"] = sale
        return ok(self.c.post("/api/v1/payments/", b, format="json")).data
    def g(self, p): r = self.c.get("/api/v1" + p); return r.data if r.status_code == 200 else {"_status": r.status_code, "_body": str(r.data)[:200]}
    def snap(self, cust=None, sup=None):
        out = {}
        if cust:
            out["customers_list"] = next((x["balance"] for x in self.g("/customers/?page_size=200")["results"] if x["id"] == cust), None)
            out["customer_detail"] = self.g(f"/customers/{cust}/")["balance"]
            out["crm_account_overview"] = self.g(f"/crm/accounts/{cust}/overview/").get("balance")
            st = self.g(f"/reports/customer-statement/?customer_id={cust}&period=custom&start_date=2020-01-01&end_date={TODAY}")
            out["customer_statement_closing_to_today"] = st.get("closing_balance")
            st2 = self.g(f"/reports/customer-statement/?customer_id={cust}&period=custom&start_date=2020-01-01&end_date=2030-12-31")
            out["customer_statement_closing_to_2030"] = st2.get("closing_balance")
            rc = self.g(f"/reports/receivables/?as_of={TODAY}")
            row = next((x for x in rc["customers"] if x["customer_id"] == cust), None)
            out["receivables_report_row"] = row["outstanding"] if row else "(not listed)"
            out["receivables_report_total"] = rc["total_outstanding"]
            out["sales_list_balance_due"] = [s["balance_due"] for s in self.g(f"/sales/?customer={cust}&page_size=100")["results"]]
        if sup:
            out["suppliers_list"] = next((x["balance"] for x in self.g("/suppliers/?page_size=200")["results"] if x["id"] == sup), None)
            out["supplier_detail"] = self.g(f"/suppliers/{sup}/")["balance"]
            st = self.g(f"/reports/supplier-statement/?supplier_id={sup}&period=custom&start_date=2020-01-01&end_date={TODAY}")
            out["supplier_statement_closing_to_today"] = st.get("closing_balance")
            st2 = self.g(f"/reports/supplier-statement/?supplier_id={sup}&period=custom&start_date=2020-01-01&end_date=2030-12-31")
            out["supplier_statement_closing_to_2030"] = st2.get("closing_balance")
            pr = self.g(f"/reports/payables/?as_of={TODAY}")
            row = next((x for x in pr["suppliers"] if x["supplier_id"] == sup), None)
            out["payables_report_row"] = row["outstanding"] if row else "(not listed)"
            out["payables_report_total"] = pr["total_outstanding"]
            out["purchases_list_balance_due"] = [s["balance_due"] for s in self.g(f"/purchases/?supplier={sup}&page_size=100")["results"]]
        dash = self.g("/dashboard/overview/")
        out["dashboard_money_owed_to_you"] = dash["receivables"]["total_outstanding"]; out["dashboard_money_you_owe"] = dash["payables"]["total_outstanding"]
        out["sum_of_all_customer_balances"] = str(sum(Decimal(x["balance"]) for x in self.g("/customers/?page_size=200")["results"]))
        out["sum_of_all_supplier_balances"] = str(sum(Decimal(x["balance"]) for x in self.g("/suppliers/?page_size=200")["results"]))
        return out
R = {}
# ---- (a) purchases/sales list "Balance due" vs later payments + returns
o = Org("a"); s = o.mk("suppliers", "Sample Supplier A Ltd"); c = o.mk("customers", "Sample Customer A Ltd")
p = o.buy(s, d(-20), "1000.00"); o.pay_sup(s, d(-10), 400)
ret = ok(o.c.post("/api/v1/purchase-returns/", {"purchase": p["id"], "return_date": d(-5), "refund_method": "credit_note", "reason": "x", "lines": [{"purchase_line": p["lines"][0]["id"], "quantity": "0.1"}]}, format="json"))
sl = o.sell(c, d(-20), "1000.00"); o.pay_cust(c, d(-10), 400)
sret = ok(o.c.post("/api/v1/sales-returns/", {"sale": sl["id"], "return_date": d(-5), "refund_method": "credit_note", "reason": "x", "lines": [{"sale_line": sl["lines"][0]["id"], "quantity": "0.1"}]}, format="json"))
R["a_list_balance_due_ignores_later_payments_and_returns"] = {"setup": "1000 purchase/sale 20 days ago, 400 paid on account, a credit-note return of 0.1 x 1000 = 100", **o.snap(c, s)}
# ---- (b) future-dated entries
o = Org("b"); s = o.mk("suppliers", "Sample Supplier A Ltd"); c = o.mk("customers", "Sample Customer A Ltd")
o.buy(s, d(-10), "200.00"); o.buy(s, d(+10), "300.00"); o.sell(c, d(-10), "200.00"); o.sell(c, d(+10), "300.00")
R["b_future_dated_purchase_and_sale"] = {"setup": "200 dated 10 days ago + 300 dated 10 days ahead, nothing paid", **o.snap(c, s)}
# ---- (c) overpaid
o = Org("c"); s = o.mk("suppliers", "Sample Supplier A Ltd"); s2 = o.mk("suppliers", "Sample Supplier B Ltd"); c = o.mk("customers", "Sample Customer A Ltd"); c2 = o.mk("customers", "Sample Customer B Ltd")
o.buy(s, d(-10), "200.00"); o.pay_sup(s, d(-5), 500); o.buy(s2, d(-10), "100.00"); o.sell(c, d(-10), "200.00"); o.pay_cust(c, d(-5), 500); o.sell(c2, d(-10), "100.00")
R["c_overpaid_supplier_and_customer"] = {"setup": "A: owed 200, paid 500 on account (-300). B: owed 100.", **o.snap(c, s)}
# ---- (d) invoice + payment on account (what the web app does) vs payment tied to the sale (API only)
o = Org("d"); c = o.mk("customers", "Sample Customer A Ltd"); c2 = o.mk("customers", "Sample Customer B Ltd")
inv = ok(o.c.post("/api/v1/invoices/", {"customer": c, "issue_date": d(-60), "due_date": d(-30), "amount_received": "0.00", "lines": [{"product": o.prod, "quantity": "1", "unit_price": "1000.00"}]}, format="json")).data
o.pay_cust(c, d(-1), 1000)
inv2 = ok(o.c.post("/api/v1/invoices/", {"customer": c2, "issue_date": d(-60), "due_date": d(-30), "amount_received": "0.00", "lines": [{"product": o.prod, "quantity": "1", "unit_price": "1000.00"}]}, format="json")).data
o.pay_cust(c2, d(-1), 1000, sale=inv2["sale"])
inv_after = o.g(f"/invoices/{inv['id']}/"); inv2_after = o.g(f"/invoices/{inv2['id']}/")
rc = o.g(f"/reports/receivables/?as_of={TODAY}")
R["d_payment_on_account_vs_tied_to_sale"] = {"setup": "invoice 1000 issued 60 days ago, due date 30 days ago (already past). Customer A paid 1000 'on account' (what the web form sends). Customer B paid 1000 tied to the sale (API field related_sale; the web form has no such field).",
    "customer_A_on_account": {"customer_balance": o.g(f"/customers/{c}/")["balance"], "invoice_payment_status": inv_after.get("payment_status"), "invoice_balance_due": inv_after.get("balance_due"), "invoice_amount_paid": inv_after.get("amount_paid")},
    "customer_B_tied_to_sale": {"customer_balance": o.g(f"/customers/{c2}/")["balance"], "invoice_payment_status": inv2_after.get("payment_status"), "invoice_balance_due": inv2_after.get("balance_due")},
    "receivables_total": rc["total_outstanding"], "receivables_rows": [x["customer_name"] for x in rc["customers"]], "invoice_fields": sorted(inv_after.keys())}
# aging uses the sale date, not the invoice due date
c3 = o.mk("customers", "Sample Customer C Ltd"); inv3 = ok(o.c.post("/api/v1/invoices/", {"customer": c3, "issue_date": d(-70), "due_date": d(+100), "amount_received": "0.00", "lines": [{"product": o.prod, "quantity": "1", "unit_price": "100.00"}]}, format="json")).data
rc = o.g(f"/reports/receivables/?as_of={TODAY}"); R["d2_aging_ignores_invoice_due_date"] = {"setup": "100 invoice issued 70 days ago with a due date 100 days in the future (not yet due)", "aging": next((x["aging"] for x in rc["customers"] if x["customer_id"] == c3), None)}
# ---- (e) deposit at quotation conversion
o = Org("e"); c = o.mk("customers", "Sample Customer A Ltd")
q = ok(o.c.post("/api/v1/quotations/", {"customer": c, "quotation_date": d(-3), "valid_until": d(20), "lines": [{"product": o.prod, "quantity": "1", "unit_price": "1000.00"}]}, format="json")).data
ok(o.c.post(f"/api/v1/quotations/{q['id']}/send/")); ok(o.c.post(f"/api/v1/quotations/{q['id']}/accept/"))
cv = ok(o.c.post(f"/api/v1/quotations/{q['id']}/convert-to-invoice/", {"due_date": d(10), "amount_received": "300.00", "bank_account": o.acct}, format="json"))
R["e_deposit_at_conversion"] = {"setup": "quotation 1000 accepted, converted to an invoice with 300 received at conversion", "invoice_status": cv.data.get("payment_status"), "invoice_amount_paid": cv.data.get("amount_paid"), "invoice_balance_due": cv.data.get("balance_due"), **o.snap(c, None)}
# ---- inactive parties
o = Org("inactive"); s = o.mk("suppliers", "Sample Supplier A Ltd"); c = o.mk("customers", "Sample Customer A Ltd")
o.buy(s, d(-10), "100.00"); o.sell(c, d(-10), "100.00")
a = o.c.patch(f"/api/v1/customers/{c}/", {"is_active": False}, format="json").status_code; b = o.c.patch(f"/api/v1/suppliers/{s}/", {"is_active": False}, format="json").status_code
R["inactive_parties"] = {"setup": "each owes/is owed 100, then deactivated", "patch_status": [a, b], **o.snap(c, s)}
# ---- rounding
o = Org("rounding"); c = o.mk("customers", "Sample Customer A Ltd"); s = o.mk("suppliers", "Sample Supplier A Ltd")
o.sell(c, d(-3), "10.01", qty="0.33"); o.sell(c, d(-3), "0.07", qty="1.5"); o.buy(s, d(-3), "10.01"); o.pay_sup(s, d(-1), "3.33")
R["rounding"] = {"setup": "sales 0.33 x 10.01 and 1.5 x 0.07 (more than 2 decimals before rounding)", **o.snap(c, s)}
# ---- sales return, cash refund vs credit note
o = Org("returns"); c = o.mk("customers", "Sample Customer A Ltd"); sl = o.sell(c, d(-10), "1000.00")
ok(o.c.post("/api/v1/sales-returns/", {"sale": sl["id"], "return_date": d(-5), "refund_method": "cash", "bank_account": o.acct, "reason": "x", "lines": [{"sale_line": sl["lines"][0]["id"], "quantity": "0.2"}]}, format="json"), 201, 200) if False else None
R["returns_note"] = "credit-note returns reduce the balance (scenario a); cash refunds are excluded by customer_balance's docstring (not exercised: cash refund of an unpaid sale is a data-entry edge case)"
# ---- sentinel: 70-day-old sale never paid vs paid once
o = Org("sentinel"); c1 = o.mk("customers", "Sample Customer A Ltd"); c2 = o.mk("customers", "Sample Customer B Ltd"); c3 = o.mk("customers", "Sample Customer C Ltd")
o.sell(c1, d(-70), "500.00"); o.sell(c2, d(-70), "500.00"); o.pay_cust(c2, d(-1), 50); o.sell(c3, d(-30), "500.00")
sc = ok(o.c.post("/api/v1/business-sentinel/scan/", {}, format="json"))
R["sentinel_stale_receivables"] = {"setup": "A: 500 sold 70 days ago, never paid. B: same but paid 50 yesterday. C: 500 sold 30 days ago, never paid.", "findings": [f["summary"] for f in sc.data["findings"] if "owes" in f["summary"]]}
# ---- roles: who can see which balance screen/endpoint
o = Org("roles"); c = o.mk("customers", "Sample Customer A Ltd"); s = o.mk("suppliers", "Sample Supplier A Ltd"); o.sell(c, d(-3), "100.00"); o.buy(s, d(-3), "100.00")
roles = {r["name"]: r for r in o.g("/roles/")["results"]}
matrix = {}
for rname, r in roles.items():
    em = f"role.{rname}@probe.example"
    ok(o.c.post("/api/v1/users/", {"email": em, "password": PW, "role": r["id"], "first_name": "R", "last_name": rname}, format="json"))
    User.objects.filter(email=em).update(must_change_password=False)
    lg = client().post("/api/v1/auth/login/", {"email": em, "password": PW, "role": rname}, format="json")
    if lg.status_code != 200: matrix[rname] = {"login": lg.status_code}; continue
    rc_ = client(lg.data["token"]); row = {"flags": {k: r.get(k) for k in ("can_manage_customers", "can_manage_suppliers", "can_view_accounting")}}
    def code(p): return rc_.get("/api/v1" + p).status_code
    row.update({"customers_list_API": code("/customers/"), "suppliers_list_API": code("/suppliers/"), "receivables_report": code("/reports/receivables/"), "payables_report": code("/reports/payables/"),
                "customer_statement": code(f"/reports/customer-statement/?customer_id={c}"), "supplier_statement": code(f"/reports/supplier-statement/?supplier_id={s}")})
    dash = rc_.get("/api/v1/dashboard/overview/"); row["dashboard_API"] = dash.status_code; row["dashboard_has_owed_cards"] = bool(dash.data.get("receivables")) if dash.status_code == 200 else None
    cl = rc_.get("/api/v1/customers/"); row["API_customer_balance_visible"] = ("balance" in cl.data["results"][0]) if cl.status_code == 200 and cl.data["results"] else None
    ov = rc_.get(f"/api/v1/crm/accounts/{c}/overview/"); row["crm_overview"] = ov.status_code; row["crm_overview_balance"] = ov.data.get("balance") if ov.status_code == 200 else None
    matrix[rname] = row
R["roles"] = matrix
# ---- tenant isolation
o1 = Org("iso1"); o2 = Org("iso2"); c = o1.mk("customers", "Sample Customer A Ltd"); o1.sell(c, d(-3), "100.00"); o2.sell(o2.mk("customers", "Sample Customer Z Ltd"), d(-3), "7.00")
R["tenant_isolation"] = {"org2_reads_org1_customer": o2.c.get(f"/api/v1/customers/{c}/").status_code, "org2_receivables_names": [x["customer_name"] for x in o2.g(f"/reports/receivables/?as_of={TODAY}")["customers"]], "org2_crm_overview": o2.c.get(f"/api/v1/crm/accounts/{c}/overview/").status_code}
# ---- pagination: how many customers load per page on the list
R["customers_page_size_default"] = len(Org("page").g("/customers/")["results"]) if False else "50 (CustomerPagination.page_size; max 200)"
# ---- the demo-story figures themselves are probed by the capture script from the demo database
open(os.environ["PROBE_OUT"], "w").write(json.dumps(R, indent=1, default=str)); print("probe written")
