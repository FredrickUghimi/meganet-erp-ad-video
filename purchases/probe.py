"""Evidence probe: runs the REAL backend's API (Django test client, throwaway Postgres database, fictional data) through
the purchase / supplier-payment edge cases the tutorial must not get wrong, and writes what the backend actually answered.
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
    try: return r.data
    except Exception: return r.content.decode()[:200]
LOG = {}
def rec(key, r): LOG[key] = {"status": r.status_code, "body": json.loads(json.dumps(body(r), default=str))}; return r
def ok(r): assert r.status_code in (200, 201), (r.status_code, body(r)); return r

reg = ok(client().post("/api/v1/auth/register/", {"organization_name": "Probe Trading", "email": "owner@probe.example", "password": PW, "first_name": "Sample", "last_name": "Owner"}, format="json"))
owner = client(reg.data["token"])
roles = {r["name"]: r["id"] for r in owner.get("/api/v1/roles/").data["results"]}
ROLE_NAMES = [n for n in roles]
for email, role in [("cashier@probe.example", "sales_staff"), ("stock@probe.example", "inventory_manager"), ("buyer@probe.example", "purchasing_staff"), ("plain@probe.example", "staff"), ("acct@probe.example", "accountant")]:
    if role in roles: ok(owner.post("/api/v1/users/", {"email": email, "password": PW, "role": roles[role], "first_name": "Sample", "last_name": role}, format="json"))
User.objects.filter(email__endswith="@probe.example").update(must_change_password=False)
def login(email, role): return client(client().post("/api/v1/auth/login/", {"email": email, "password": PW, "role": role}, format="json").data["token"])
cashier, stock, buyer, plain = login("cashier@probe.example", "sales_staff"), login("stock@probe.example", "inventory_manager"), login("buyer@probe.example", "purchasing_staff"), login("plain@probe.example", "staff")
FLAGS = ("can_manage_suppliers", "can_manage_purchases", "can_record_payments", "can_manage_purchase_returns", "can_manage_inventory", "can_record_sales", "can_view_documents", "can_view_accounting")
LOG["role_flags_default"] = {n: {k: v for k, v in owner.get(f"/api/v1/roles/{i}/").data.items() if k in FLAGS} for n, i in roles.items()}
LOG["role_names"] = ROLE_NAMES

acct = owner.get("/api/v1/bank-accounts/").data["results"][0]; ACC = acct["id"]
bank2 = ok(owner.post("/api/v1/bank-accounts/", {"name": "Empty Account", "bank_name": "Sample Bank"}, format="json")).data["id"]
ok(owner.post(f"/api/v1/bank-accounts/{ACC}/opening-balance/", {"opening_balance": "1000.00", "opening_balance_date": "2026-11-01"}, format="json"))
sup = ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier A Ltd", "phone_number": "555 0111"}, format="json")).data["id"]
sup2 = ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier B Ltd"}, format="json")).data["id"]
def product(sku, name, **kw):
    return ok(owner.post("/api/v1/products/", {"item_type": "product", "sku": sku, "name": name, "unit_price": "25.00", "track_inventory": True, **kw}, format="json")).data
P = product("P-1", "Probe Widget")
def P_(): return owner.get(f"/api/v1/products/{P['id']}/").data
def snap(): p = P_(); return {"qty": p["quantity_on_hand"], "avg_cost": p["cost_price"]}
def owed(s=None): return owner.get(f"/api/v1/suppliers/{s or sup}/").data["balance"]
def cash(a=None): return [x for x in owner.get("/api/v1/bank-accounts/").data["results"] if x["id"] == (a or ACC)][0]["current_balance"]
def dash(): d = owner.get("/api/v1/dashboard/overview/").data; return {"money_you_owe": d["payables"]["total_outstanding"], "cash": d["cash_position"]}
def buy(qty, cost, paid="0.00", date="2026-11-02", s=None, c=None, bank=None, pid=None, extra=None):
    d = {"supplier": s or sup, "purchase_date": date, "amount_paid": paid, "lines": [{"product": pid or P["id"], "quantity": str(qty), "unit_cost": str(cost)}]}
    if bank or float(paid) > 0: d["bank_account"] = bank or ACC
    d.update(extra or {})
    return (c or owner).post("/api/v1/purchases/", d, format="json")
def pay(amount, s=None, purchase=None, bank=None, date="2026-11-03", c=None, method="Bank Transfer"):
    d = {"direction": "to_supplier", "supplier": s or sup, "amount": str(amount), "payment_date": date, "method": method, "bank_account": bank or ACC}
    if purchase: d["related_purchase"] = purchase
    return (c or owner).post("/api/v1/payments/", d, format="json")

# 1 a purchase paid later: stock, average cost, owed, cash
LOG["before"] = {"stock": snap(), "owed": owed(), "cash": cash(), "dashboard": dash()}
r = ok(buy(10, "10.00")); b1 = r.data; LOG["purchase_1_paid_later"] = {"response": json.loads(json.dumps(b1, default=str)), "stock": snap(), "owed": owed(), "cash": cash(), "dashboard": dash()}
r = ok(buy(10, "20.00", paid="50.00")); b2 = r.data; LOG["purchase_2_part_paid_now"] = {"total": b2["total_amount"], "amount_paid": b2["amount_paid"], "balance_due": b2["balance_due"], "stock": snap(), "owed": owed(), "cash": cash()}
LOG["purchase_fields"] = sorted(b1.keys())
# 2 payment to a supplier "on account" (what the web form sends) and linked to a purchase (API only)
r = ok(pay(100)); LOG["payment_on_account_100"] = {"fields": sorted(r.data.keys()), "owed": owed(), "cash": cash(), "dashboard": dash(), "purchase_1_balance_due_after": owner.get(f"/api/v1/purchases/{b1['id']}/").data["balance_due"]}
r = ok(pay(100, purchase=b1["id"])); LOG["payment_linked_to_purchase_100"] = {"related_purchase": r.data["related_purchase"], "owed": owed(), "purchase_1_balance_due_after": owner.get(f"/api/v1/purchases/{b1['id']}/").data["balance_due"]}
rec("linked_overpay", pay(5000, purchase=b1["id"]))
rec("linked_wrong_supplier", pay(10, s=sup2, purchase=b1["id"]))
# 3 paying more than is owed, on account (no purchase linked)
LOG["owed_before_overpay"] = owed()
rec("overpay_on_account_2000", pay(2000)); LOG["after_overpay_on_account"] = {"owed": owed(), "cash": cash(), "payables_report": owner.get("/api/v1/reports/payables/").data["total_outstanding"], "dashboard": dash()}
# 4 paying from an account with too little money
rec("pay_from_empty_account", pay(10, bank=bank2))
rec("pay_exceeding_cash", pay(99999))
rec("buy_paid_now_from_empty_account", buy(1, "10.00", paid="10.00", bank=bank2)); LOG["after_buy_from_empty_account"] = {"cash_empty_account": cash(bank2), "stock": snap()}
# 5 bad quantities, costs, dates, suppliers, products
rec("zero_quantity", buy(0, "10.00")); rec("negative_quantity", buy(-3, "10.00")); rec("negative_cost", buy(1, "-5.00")); rec("zero_cost_zero_total", buy(1, "0.00"))
LOG["zero_cost_in_a_mixed_purchase"] = None
rec("paid_more_than_total", buy(1, "10.00", paid="50.00")); rec("negative_paid", buy(1, "10.00", paid="-5.00"))
rec("paid_without_bank_account_multi", None) if False else None
rec("future_date_2030", buy(1, "10.00", date="2030-01-01")); LOG["after_future_dated"] = {"owed": owed(), "payables_today": owner.get("/api/v1/reports/payables/").data["total_outstanding"], "stock": snap()}
rec("back_dated_2020", buy(1, "10.00", date="2020-01-01")); LOG["after_back_dated"] = {"stock": snap()}
rec("empty_lines", owner.post("/api/v1/purchases/", {"supplier": sup, "purchase_date": "2026-11-02", "lines": []}, format="json"))
svc = ok(owner.post("/api/v1/products/", {"item_type": "service", "name": "Probe Service", "unit_price": "10.00"}, format="json")).data
rec("buy_a_service", buy(1, "10.00", pid=svc["id"]))
inactive_p = product("P-2", "Inactive Probe Widget"); owner.patch(f"/api/v1/products/{inactive_p['id']}/", {"is_active": False}, format="json")
rec("buy_inactive_product", buy(1, "10.00", pid=inactive_p["id"]))
sup_off = ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier Off Ltd"}, format="json")).data["id"]
ok(owner.patch(f"/api/v1/suppliers/{sup_off}/", {"is_active": False}, format="json"))
LOG["inactive_supplier_listed_by_active_filter"] = [s["name"] for s in owner.get("/api/v1/suppliers/?is_active=true").data["results"]]
rec("buy_from_inactive_supplier", buy(1, "10.00", s=sup_off)); rec("pay_inactive_supplier", pay(1, s=sup_off))
LOG["inactive_supplier_owed_after_probe"] = owed(sup_off)
# 6 edit / delete after the fact
pid1 = b1["id"]
for m, name in (("patch", "edit"), ("put", "replace"), ("delete", "delete")):
    r = getattr(owner, m)(f"/api/v1/purchases/{pid1}/", {"lines": []} if m != "delete" else None, format="json"); rec(f"purchase_{name}", r)
payid = owner.get("/api/v1/payments/?direction=to_supplier").data["results"][0]["id"]
for m, name in (("patch", "edit"), ("delete", "delete")):
    r = getattr(owner, m)(f"/api/v1/payments/{payid}/", {"amount": "1.00"} if m != "delete" else None, format="json"); rec(f"payment_{name}", r)
LOG["supplier_delete_with_history"] = None
rec("supplier_delete_with_history", owner.delete(f"/api/v1/suppliers/{sup}/"))
sup_new = ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier New Ltd"}, format="json")).data["id"]
rec("supplier_delete_unused", owner.delete(f"/api/v1/suppliers/{sup_new}/"))
# 7 purchase returns
LOG["return_setup"] = {"stock": snap(), "owed": owed(), "cash": cash(), "avg_cost": snap()["avg_cost"]}
line1 = b1["lines"][0]["id"]; line2 = b2["lines"][0]["id"]
def ret(purchase, line, qty, method="credit_note", bank=None, c=None, date="2026-11-04"):
    d = {"purchase": purchase, "return_date": date, "refund_method": method, "reason": "Damaged", "lines": [{"purchase_line": line, "quantity": str(qty)}]}
    if bank: d["bank_account"] = bank
    return (c or owner).post("/api/v1/purchase-returns/", d, format="json")
rec("return_more_than_bought", ret(pid1, line1, 11))
rec("return_zero", ret(pid1, line1, 0)); rec("return_negative", ret(pid1, line1, -1))
r = ret(pid1, line1, 4); rec("return_4_credit_note", r); LOG["after_return_credit_note"] = {"stock": snap(), "owed": owed(), "cash": cash(), "avg_cost_unchanged": snap()["avg_cost"]}
rec("return_the_rest_plus_one", ret(pid1, line1, 7)); rec("return_wrong_line", ret(pid1, line2, 1) if False else ret(pid1, line2, 1))
r = ret(b2["id"], line2, 2, method="cash_refund", bank=ACC); rec("return_2_cash_refund", r); LOG["after_return_cash_refund"] = {"stock": snap(), "owed": owed(), "cash": cash()}
rec("return_cash_refund_without_account", ret(b2["id"], line2, 1, method="cash_refund"))
LOG["credit_note_larger_than_owed"] = None
# stock sold before return: cannot return what is no longer on hand
cust = ok(owner.post("/api/v1/customers/", {"name": "Sample Customer A Ltd", "phone": "555 0101"}, format="json")).data["id"]
st = snap()["qty"]
rec("sell_all_stock", owner.post("/api/v1/sales/", {"customer": cust, "sale_date": "2026-11-05", "amount_received": "0.00", "lines": [{"product": P["id"], "quantity": str(st), "unit_price": "25.00"}]}, format="json"))
rec("return_after_stock_sold", ret(b2["id"], line2, 1)); LOG["after_sell_all"] = snap()
# average cost walk-through (fresh product): 10 @ 10 then 10 @ 20, then return 5 of the 20s, then buy 10 @ 30
Q = product("P-3", "Avg Probe Widget");
def snapq(): p = owner.get(f"/api/v1/products/{Q['id']}/").data; return [p["quantity_on_hand"], p["cost_price"]]
ra = ok(buy(10, "10.00", pid=Q["id"])); LOG["avg_walk"] = {"10@10": snapq()}
rb = ok(buy(10, "20.00", pid=Q["id"])); LOG["avg_walk"]["+10@20"] = snapq()
rc = ret(rb.data["id"], rb.data["lines"][0]["id"], 5); LOG["avg_walk"]["return 5 of the @20 lot"] = snapq() + [rc.status_code]
ok(buy(10, "30.00", pid=Q["id"])); LOG["avg_walk"]["+10@30"] = snapq()
# 8 who can do what
for name, c in (("sales_staff", cashier), ("inventory_manager", stock), ("purchasing_staff", buyer), ("staff", plain)):
    LOG.setdefault("role_access", {})[name] = {
        "list_suppliers": c.get("/api/v1/suppliers/").status_code, "create_supplier": c.post("/api/v1/suppliers/", {"name": f"By {name}"}, format="json").status_code,
        "list_purchases": c.get("/api/v1/purchases/").status_code, "create_purchase": buy(1, "10.00", c=c).status_code,
        "list_payments_to_supplier": c.get("/api/v1/payments/?direction=to_supplier").status_code, "create_supplier_payment": pay(1, c=c).status_code,
        "list_purchase_returns": c.get("/api/v1/purchase-returns/").status_code, "payables_report": c.get("/api/v1/reports/payables/").status_code,
        "supplier_statement": c.get(f"/api/v1/reports/supplier-statement/?supplier_id={sup}").status_code,
        "dashboard_payables_shown": "payables" in c.get("/api/v1/dashboard/overview/").data and c.get("/api/v1/dashboard/overview/").data.get("payables") is not None}
# 9 statement, payables, audit
LOG["supplier_statement"] = {"status": owner.get(f"/api/v1/reports/supplier-statement/?supplier_id={sup}&period=this_financial_year").status_code}
st = owner.get(f"/api/v1/reports/supplier-statement/?supplier_id={sup}&period=this_financial_year").data
LOG["supplier_statement"].update({"keys": sorted(st.keys()), "closing_balance": st.get("closing_balance"), "entries": [{k: e.get(k) for k in ("date", "description", "debit", "credit", "balance")} for e in (st.get("entries", {}).get("results", []) if isinstance(st.get("entries"), dict) else [])]})
LOG["supplier_balance_equals_statement"] = [owed(), st.get("closing_balance")]
LOG["audit_actions"] = sorted({e["action"] for e in owner.get("/api/v1/audit-logs/?page_size=200").data["results"]})
LOG["audit_purchase_payment_rows"] = [{"action": e["action"], "meta": e.get("metadata")} for e in owner.get("/api/v1/audit-logs/?page_size=200").data["results"] if e["action"].split(".")[0] in ("purchase", "payment", "purchase_return", "supplier")][:12]
LOG["stock_movements_for_probe_widget"] = [f"{m['movement_type']} {m['quantity_delta']} {m['reference']}" for m in owner.get(f"/api/v1/stock-movements/?page_size=100").data["results"] if m["product_name"] == "Probe Widget"]
out = os.environ["PROBE_OUT"]; open(out, "w").write(json.dumps(LOG, indent=1, default=str)); print("wrote", out)
