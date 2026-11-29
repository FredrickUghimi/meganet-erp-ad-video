"""Evidence probe for the Getting Started tutorial: drives the REAL backend API (Django test client, throwaway Postgres database,
fictional data, sign-up switched on only for this run) through everything a brand-new business does, plus the edge cases the
video must not get wrong, and writes what the backend actually answered.
usage (from the mega-net-erp-cloud checkout, DATABASE_URL pointing at a throwaway EMPTY DB):
    PROBE_OUT=/path/evidence/api_probe.json REGISTRATION_ENABLED=true python3 manage.py shell < probe.py
Nothing here is shown on screen; it backs the claims the video makes and the risks listed in the report."""
import json, os, secrets, re
from rest_framework.test import APIClient

PW = "Aa1!" + secrets.token_urlsafe(18)
def client(tok=None):
    c = APIClient(HTTP_HOST="localhost")
    if tok: c.credentials(HTTP_AUTHORIZATION=f"Token {tok}")
    return c
def body(r):
    try: return json.loads(json.dumps(r.data, default=str))
    except Exception: return r.content[:200].decode("latin1")
LOG = {}
def rec(key, r, keep=False):
    LOG[key] = {"status": r.status_code, "body": body(r) if (keep or r.status_code >= 400) else "ok"}; return r
def ok(r): assert r.status_code in (200, 201, 204), (r.status_code, body(r)); return r

# --- sign-up edge cases (before the real one) ---
reg_url = "/api/v1/auth/register/"
base = {"organization_name": "Probe Trading", "business_name": "Probe Trading", "first_name": "Sample", "last_name": "Owner"}
rec("signup_short_password", client().post(reg_url, {**base, "email": "a1@probe.example", "password": "Ab1!xyz"}, format="json"))
rec("signup_common_password", client().post(reg_url, {**base, "email": "a2@probe.example", "password": "password1234"}, format="json"))
rec("signup_numeric_password", client().post(reg_url, {**base, "email": "a3@probe.example", "password": "1234567890123"}, format="json"))
rec("signup_password_like_email", client().post(reg_url, {**base, "email": "samplecolumn@probe.example", "password": "samplecolumn"}, format="json"))
rec("signup_bad_email", client().post(reg_url, {**base, "email": "not-an-email", "password": PW}, format="json"))
rec("signup_no_org_name", client().post(reg_url, {"email": "a4@probe.example", "password": PW}, format="json"))
reg = ok(client().post(reg_url, {"organization_name": "Probe Trading", "email": "owner@probe.example", "password": PW, "first_name": "Sample", "last_name": "Owner"}, format="json"))
LOG["signup_ok_response_keys"] = {"top": list(reg.data), "user": reg.data["user"] | {"id": "n"}, "organization": reg.data["organization"]}
rec("signup_duplicate_email", client().post(reg_url, {**base, "email": "owner@probe.example", "password": PW}, format="json"))
rec("signup_duplicate_email_upper", client().post(reg_url, {**base, "email": "OWNER@PROBE.EXAMPLE", "password": PW}, format="json"))
reg2 = rec("signup_same_org_name_other_email", client().post(reg_url, {**base, "email": "owner2@probe.example", "password": PW}, format="json"), True)
if reg2.status_code == 201: LOG["signup_same_org_name_slug"] = reg2.data["organization"]["slug"]
owner = client(reg.data["token"])

# --- what a brand-new owner gets ---
me = owner.get("/api/v1/auth/me/"); LOG["me"] = body(me)
LOG["must_change_password_owner"] = body(me).get("must_change_password") if isinstance(body(me), dict) else None
bs = owner.get("/api/v1/business-settings/"); LOG["business_settings_new"] = {k: v for k, v in body(bs).items() if k != "logo_data_url"}; LOG["logo_data_url_new"] = body(bs).get("logo_data_url")
LOG["dashboard_new"] = body(owner.get("/api/v1/dashboard/overview/")) if owner.get("/api/v1/dashboard/overview/").status_code == 200 else owner.get("/api/v1/dashboard/overview/").status_code
for name, url in [("customers", "customers/"), ("products", "products/"), ("suppliers", "suppliers/"), ("sales", "sales/"), ("invoices", "invoices/"), ("receipts", "receipts/"), ("expenses", "expenses/"), ("expense_categories", "expense-categories/"), ("bank_accounts", "bank-accounts/"), ("accounts", "accounts/?page_size=200"), ("employees", "employees/"), ("payroll_rules", "payroll/rules/"), ("audit_logs", "audit-logs/?page_size=100"), ("users", "users/")]:
    r = owner.get("/api/v1/" + url)
    d = body(r)
    if isinstance(d, dict) and "results" in d:
        LOG["new_" + name] = {"status": r.status_code, "count": d.get("count", len(d["results"])), "items": [ (x.get("name") or x.get("action") or x.get("email") or x.get("code") or str(x)[:60]) for x in d["results"][:40]]}
    else: LOG["new_" + name] = {"status": r.status_code, "body": str(d)[:300]}
LOG["new_accounts_detail"] = [{"name": a.get("name"), "type": a.get("account_type_name") or a.get("account_type"), "code": a.get("code")} for a in body(owner.get("/api/v1/accounts/?page_size=200"))["results"]] if owner.get("/api/v1/accounts/?page_size=200").status_code == 200 else None

# --- first customer, product, service ---
cust = ok(owner.post("/api/v1/customers/", {"name": "Sample Customer Ltd", "phone_number": "555 0101", "email": "customer@sample.example", "address": "5 Example Road"}, format="json")); cid = cust.data["id"]
LOG["customer_response_keys"] = list(cust.data)
rec("product_without_sku", owner.post("/api/v1/products/", {"name": "Notebook", "unit_price": "10.00"}, format="json"), True)
prod = ok(owner.post("/api/v1/products/", {"name": "Printer paper (ream)", "sku": "PAPER-001", "unit_price": "12.50", "item_type": "product", "track_inventory": False}, format="json")); pid = prod.data["id"]
tracked = ok(owner.post("/api/v1/products/", {"name": "Tracked item", "sku": "TRK-001", "unit_price": "5.00", "item_type": "product", "track_inventory": True}, format="json"))
svc = ok(owner.post("/api/v1/products/", {"name": "Consultation", "sku": "SVC-001", "unit_price": "40.00", "item_type": "service"}, format="json")); sid = svc.data["id"]
LOG["product_response"] = {k: prod.data[k] for k in ("item_type", "track_inventory", "unit_price", "quantity_on_hand")}
rec("sale_tracked_item_no_stock", owner.post("/api/v1/sales/", {"customer": cid, "sale_date": "2026-11-27", "lines": [{"product": tracked.data["id"], "quantity": "1", "unit_price": "5.00"}]}, format="json"), True)

# --- first invoice paths ---
today = "2026-11-27"
rec("walkin_credit_sale_refused", owner.post("/api/v1/sales/", {"sale_date": today, "lines": [{"product": pid, "quantity": "1", "unit_price": "12.50"}]}, format="json"), True)
rec("settings_change_currency_before_transactions", owner.patch("/api/v1/business-settings/", {"currency_code": "USD", "financial_year_start_month": 4}, format="json"), True)
rec("settings_blank_business_name", owner.patch("/api/v1/business-settings/", {"business_name": ""}, format="json"), True)
rec("settings_bad_timezone", owner.patch("/api/v1/business-settings/", {"timezone": "Nowhere/City"}, format="json"), True)
rec("settings_bad_currency", owner.patch("/api/v1/business-settings/", {"currency_code": "XXX"}, format="json"), True)
ok(owner.patch("/api/v1/business-settings/", {"business_name": "Demo Trading Company", "address": "12 Sample Street", "phone_number": "555 0100", "contact_email": "hello@sample.example", "currency_code": "NGN", "financial_year_start_month": 1}, format="json"))
sale = ok(owner.post("/api/v1/sales/", {"customer": cid, "sale_date": today, "lines": [{"product": pid, "quantity": "4", "unit_price": "12.50"}, {"product": sid, "quantity": "1", "unit_price": "40.00"}]}, format="json"))
LOG["sale_no_amount_received"] = {k: sale.data.get(k) for k in ("total_amount", "amount_received", "balance_due")}
inv = body(owner.get("/api/v1/invoices/"))
LOG["invoices_after_first_sale"] = [{k: i.get(k) for k in ("id", "invoice_number", "customer_name", "payment_status", "total_amount", "balance_due", "issue_date", "due_date")} for i in inv["results"]]
LOG["receipts_after_credit_sale"] = body(owner.get("/api/v1/receipts/"))["count"]
iid = inv["results"][0]["id"]
pdf = owner.get(f"/api/v1/invoices/{iid}/pdf/")
LOG["invoice_pdf"] = {"status": pdf.status_code, "content_type": pdf["Content-Type"], "disposition": pdf.get("Content-Disposition"), "bytes": len(pdf.content)}
open(os.environ["PROBE_OUT"].replace("api_probe.json", "probe_invoice.pdf"), "wb").write(pdf.content)
rec("invoice_post_direct", owner.post("/api/v1/invoices/", {"customer": cid, "issue_date": today, "due_date": "2026-12-27", "lines": [{"product": pid, "quantity": "1", "unit_price": "12.50"}]}, format="json"), True)
rec("settings_change_currency_after_transactions", owner.patch("/api/v1/business-settings/", {"currency_code": "USD"}, format="json"), True)
rec("settings_change_fy_after_transactions", owner.patch("/api/v1/business-settings/", {"financial_year_start_month": 7}, format="json"), True)
rec("settings_change_address_after_transactions", owner.patch("/api/v1/business-settings/", {"address": "14 Sample Street"}, format="json"))
rec("settings_change_timezone_after_transactions", owner.patch("/api/v1/business-settings/", {"timezone": "UTC"}, format="json"))
rec("business_name_change_applies_to_issued_pdf", owner.patch("/api/v1/business-settings/", {"business_name": "Demo Trading Company"}, format="json"))
rec("sale_paid_without_bank_account", owner.post("/api/v1/sales/", {"customer": cid, "sale_date": today, "amount_received": "10.00", "lines": [{"product": pid, "quantity": "1", "unit_price": "12.50"}]}, format="json"), True)
LOG["quotations_endpoint_exists"] = owner.get("/api/v1/quotations/").status_code
# --- audit ---
LOG["audit_after_all"] = [{"action": e["action"], "actor": e["actor_email"]} for e in body(owner.get("/api/v1/audit-logs/?page_size=100"))["results"]][::-1]
# --- login for the new owner ---
rec("owner_first_login_owner_role", client().post("/api/v1/auth/login/", {"email": "owner@probe.example", "password": PW, "role": "owner"}, format="json"))
rec("owner_login_wrong_role", client().post("/api/v1/auth/login/", {"email": "owner@probe.example", "password": PW, "role": "admin"}, format="json"), True)
# --- isolation: second org cannot see first org's data ---
o2 = client(reg2.data["token"]) if reg2.status_code == 201 else None
if o2: LOG["second_org_sees"] = {"customers": body(o2.get("/api/v1/customers/"))["count"], "invoices": body(o2.get("/api/v1/invoices/"))["count"], "foreign_invoice_by_id": o2.get(f"/api/v1/invoices/{iid}/").status_code}
json.dump(LOG, open(os.environ["PROBE_OUT"], "w"), indent=1, default=str); print("probe done", len(LOG))
