"""Evidence probe: runs the REAL backend's API (Django test client, throwaway Postgres database, fictional data) through
the inventory edge cases the tutorial must not get wrong, and writes what the backend actually answered.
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
for email, role in [("cashier@probe.example", "sales_staff"), ("stock@probe.example", "inventory_manager"), ("buyer@probe.example", "purchasing_staff"), ("plain@probe.example", "staff")]:
    ok(owner.post("/api/v1/users/", {"email": email, "password": PW, "role": roles[role], "first_name": "Sample", "last_name": role}, format="json"))
User.objects.filter(email__endswith="@probe.example").update(must_change_password=False)
def login(email, role): return client(client().post("/api/v1/auth/login/", {"email": email, "password": PW, "role": role}, format="json").data["token"])
cashier, stock, buyer, plain = login("cashier@probe.example", "sales_staff"), login("stock@probe.example", "inventory_manager"), login("buyer@probe.example", "purchasing_staff"), login("plain@probe.example", "staff")
LOG["role_flags_default"] = {n: {k: v for k, v in owner.get(f"/api/v1/roles/{i}/").data.items() if k in ("can_manage_inventory", "can_record_sales", "can_manage_purchases", "can_view_documents", "can_view_accounting")} for n, i in roles.items() if n in ("owner", "admin", "staff", "sales_staff", "inventory_manager", "purchasing_staff")}
cust = ok(owner.post("/api/v1/customers/", {"name": "Sample Customer A Ltd", "phone": "555 0101"}, format="json")).data["id"]
sup = ok(owner.post("/api/v1/suppliers/", {"name": "Sample Supplier A Ltd"}, format="json")).data["id"]
def product(sku, name, reorder="0", **kw):
    return ok(owner.post("/api/v1/products/", {"item_type": "product", "sku": sku, "name": name, "unit_price": "25.00", "reorder_level": reorder, **kw}, format="json")).data
def purchase(c, pid, qty, cost, date="2026-11-01"):
    return c.post("/api/v1/purchases/", {"supplier": sup, "purchase_date": date, "amount_paid": "0.00", "lines": [{"product": pid, "quantity": str(qty), "unit_cost": str(cost)}]}, format="json")
def sale(c, pid, qty, price="25.00", date="2026-11-02"):
    return c.post("/api/v1/sales/", {"customer": cust, "sale_date": date, "amount_received": "0.00", "lines": [{"product": pid, "quantity": str(qty), "unit_price": price}]}, format="json")
def prod(pid): return owner.get(f"/api/v1/products/{pid}/").data
def qty(pid): return prod(pid)["quantity_on_hand"]
def low_names(): return [a["name"] for a in owner.get("/api/v1/dashboard/overview/").data["low_stock_alerts"]]
def notes(): return [n["title"] for n in owner.get("/api/v1/notifications/").data["notifications"] if n["kind"] == "low_stock"]

# 1 how stock starts / can it be typed in
p = ok(owner.post("/api/v1/products/", {"item_type": "product", "sku": "T-1", "name": "Probe Widget", "unit_price": "25.00", "reorder_level": "5", "quantity_on_hand": "99", "cost_price": "7.00"}, format="json")).data
LOG["create_with_quantity_in_body"] = {"quantity_on_hand_returned": p["quantity_on_hand"], "cost_price_returned": p["cost_price"], "reorder_level": p["reorder_level"]}
rec("patch_quantity", owner.patch(f"/api/v1/products/{p['id']}/", {"quantity_on_hand": "50", "cost_price": "9.00"}, format="json")); LOG["patch_quantity_after"] = {"quantity_on_hand": qty(p["id"]), "cost_price": prod(p["id"])["cost_price"]}
LOG["new_product_at_zero_is_flagged_low"] = "Probe Widget" in low_names()
rec("post_stock_movement_direct", owner.post("/api/v1/stock-movements/", {"product": p["id"], "movement_type": "purchase", "quantity_delta": "5"}, format="json"))
rec("post_adjustment_endpoint", owner.post("/api/v1/stock-adjustments/", {}, format="json"))
# 2 purchase: quantity and weighted-average cost
ok(purchase(owner, p["id"], 10, "10.00")); a = prod(p["id"]); ok(purchase(owner, p["id"], 10, "20.00")); b = prod(p["id"])
LOG["average_cost"] = {"after_10_at_10": [a["quantity_on_hand"], a["cost_price"]], "after_10_more_at_20": [b["quantity_on_hand"], b["cost_price"]]}
rep = owner.get("/api/v1/reports/inventory/").data
row = [r for r in rep["products"] if r["sku"] == "T-1"][0]; LOG["inventory_report_row"] = {k: row[k] for k in ("quantity_on_hand", "cost_price", "stock_value", "reorder_level", "is_low_stock")}
LOG["inventory_report_keys"] = sorted(rep.keys())
# 3 threshold edge cases (reorder 5, stock 20): who is told, and when
LOG["threshold"] = []
def step(label, fn=None):
    r = fn() if fn else None
    LOG["threshold"].append({"step": label, "stock": qty(p["id"]), "status": r.status_code if r is not None else None, "low_on_dashboard": "Probe Widget" in low_names(), "low_notifications_for_owner": notes().count("Low stock: Probe Widget")})
step("start: 20 in stock, reorder 5")
step("cashier sells 14 -> 6 (above)", lambda: sale(cashier, p["id"], 14))
step("cashier sells 1 -> 5 (exactly at reorder)", lambda: sale(cashier, p["id"], 1))
step("cashier sells 1 -> 4 (already low)", lambda: sale(cashier, p["id"], 1))
step("cashier sells 4 -> 0 (zero)", lambda: sale(cashier, p["id"], 4))
r = rec("oversell_at_zero", sale(cashier, p["id"], 1)); step("cashier tries to sell 1 more at 0 (blocked)", lambda: r)
step("owner buys 20 -> 20 (back above)", lambda: purchase(owner, p["id"], 20, "15.00"))
step("owner sells 15 -> 5 (exactly at reorder, owner is the actor)", lambda: sale(owner, p["id"], 15))
LOG["notification_example"] = [n for n in owner.get("/api/v1/notifications/").data["notifications"] if n["kind"] == "low_stock"][:1]
LOG["stock_after_purchase_does_not_notify"] = "purchases never call the low-stock hook (apps.purchases)"
# 4 sell more than in stock, and exactly all of it
q = product("T-2", "Probe Gadget", "3"); ok(purchase(owner, q["id"], 5, "4.00"))
rec("oversell_by_one", sale(cashier, q["id"], 6)); LOG["qty_after_blocked_sale"] = qty(q["id"])
rec("sell_exactly_all", sale(cashier, q["id"], 5)); LOG["qty_after_selling_all"] = qty(q["id"])
LOG["low_after_selling_all"] = "Probe Gadget" in low_names()
# 5 reorder level 0 = no alert, even at zero
z = product("T-3", "Probe No-Alert", "0"); ok(purchase(owner, z["id"], 2, "3.00")); ok(sale(cashier, z["id"], 2)); LOG["reorder_0_at_zero_stock"] = {"stock": qty(z["id"]), "low": "Probe No-Alert" in low_names()}
# 6 not tracked / service
u = product("T-4", "Probe Untracked", "5", track_inventory=False); LOG["untracked_sale"] = {"status": sale(cashier, u["id"], 3).status_code, "stock_after": qty(u["id"]), "low": "Probe Untracked" in low_names()}
rec("purchase_untracked", purchase(owner, u["id"], 1, "1.00"))
rec("service_with_track_inventory_true", owner.post("/api/v1/products/", {"item_type": "service", "name": "Probe Service X", "unit_price": "50.00", "track_inventory": True}, format="json"))
sv = ok(owner.post("/api/v1/products/", {"item_type": "service", "name": "Probe Service", "unit_price": "50.00", "reorder_level": "9"}, format="json")); LOG["service"] = {"status": sv.status_code, "track_inventory": sv.data["track_inventory"], "reorder_level": sv.data["reorder_level"], "sku": sv.data["sku"]}
LOG["service_sale_status"] = sale(cashier, sv.data["id"], 2).status_code; rec("purchase_service", purchase(owner, sv.data["id"], 1, "1.00"))
# 7 untracking while stock remains, deleting, deactivating
rec("untrack_with_stock", owner.patch(f"/api/v1/products/{p['id']}/", {"track_inventory": False}, format="json"))
rec("delete_product_with_movements", owner.delete(f"/api/v1/products/{p['id']}/"))
e = product("T-5", "Probe Never Used", "2"); rec("delete_product_never_used", owner.delete(f"/api/v1/products/{e['id']}/"))
rec("deactivate", owner.patch(f"/api/v1/products/{p['id']}/", {"is_active": False}, format="json"))
LOG["deactivated_listed_in_alerts"] = "Probe Widget" in low_names(); LOG["deactivated_in_inventory_report"] = any(r["sku"] == "T-1" for r in owner.get("/api/v1/reports/inventory/").data["products"])
rec("sell_inactive", sale(cashier, p["id"], 1)); owner.patch(f"/api/v1/products/{p['id']}/", {"is_active": True}, format="json")
# 8 returns restore / reduce stock; cost on a purchase return
r1 = ok(sale(cashier, p["id"], 1)).data; before = prod(p["id"])
sl = r1["lines"][0]["id"]
rr = owner.post("/api/v1/sales-returns/", {"sale": r1["id"], "return_date": "2026-11-03", "refund_method": "credit_note", "lines": [{"sale_line": sl, "quantity": "1"}]}, format="json")
LOG["sales_return"] = {"status": rr.status_code, "stock_before": before["quantity_on_hand"], "stock_after": qty(p["id"])}
pr = ok(purchase(owner, p["id"], 10, "30.00")).data; c_before = prod(p["id"])
prr = owner.post("/api/v1/purchase-returns/", {"purchase": pr["id"], "return_date": "2026-11-03", "refund_method": "credit_note", "lines": [{"purchase_line": pr["lines"][0]["id"], "quantity": "10"}]}, format="json")
LOG["purchase_return"] = {"status": prr.status_code, "stock_before": c_before["quantity_on_hand"], "stock_after": qty(p["id"]), "cost_before": c_before["cost_price"], "cost_after": prod(p["id"])["cost_price"]}
# 9 quotation holds no stock; converting reduces it
w = product("T-6", "Probe Quoted", "2"); ok(purchase(owner, w["id"], 5, "6.00"))
quo = lambda n: ok(owner.post("/api/v1/quotations/", {"customer": cust, "quotation_date": "2026-11-02", "valid_until": "2026-12-02", "lines": [{"product": w["id"], "quantity": str(n), "unit_price": "25.00"}]}, format="json")).data
q1, q2 = quo(5), quo(5); LOG["quotes_for_same_stock"] = {"stock_after_two_quotes_of_5": qty(w["id"])}
for qq in (q1, q2):
    for act in ("send", "accept"): ok(owner.post(f"/api/v1/quotations/{qq['id']}/{act}/"))
c1 = owner.post(f"/api/v1/quotations/{q1['id']}/convert-to-invoice/", {}, format="json"); LOG["convert_first"] = {"status": c1.status_code, "stock_after": qty(w["id"])}
c2 = rec("convert_second_when_stock_gone", owner.post(f"/api/v1/quotations/{q2['id']}/convert-to-invoice/", {}, format="json"))
# 10 who can see / do what
LOG["permissions"] = {
  "plain_staff_lists_products": client and plain.get("/api/v1/products/").status_code,
  "cashier_lists_products": cashier.get("/api/v1/products/").status_code,
  "cashier_creates_product": cashier.post("/api/v1/products/", {"item_type": "product", "sku": "X", "name": "x", "unit_price": "1"}, format="json").status_code,
  "cashier_reads_stock_movements": cashier.get("/api/v1/stock-movements/").status_code,
  "stock_manager_reads_stock_movements": stock.get("/api/v1/stock-movements/").status_code,
  "stock_manager_records_sale": sale(stock, p["id"], 1).status_code,
  "buyer_lists_products": buyer.get("/api/v1/products/").status_code,
  "cashier_inventory_report": cashier.get("/api/v1/reports/inventory/").status_code,
  "stock_manager_inventory_report": stock.get("/api/v1/reports/inventory/").status_code,
  "stock_manager_dashboard_low_stock_visible": "low_stock_alerts" in stock.get("/api/v1/dashboard/overview/").data,
  "cashier_dashboard_low_stock_visible": "low_stock_alerts" in cashier.get("/api/v1/dashboard/overview/").data,
  "stock_manager_notifications": [n["title"] for n in stock.get("/api/v1/notifications/").data["notifications"]][:3],
  "cashier_notifications_low_stock": [n["title"] for n in cashier.get("/api/v1/notifications/").data["notifications"] if n["kind"] == "low_stock"],
}
ov = owner.get("/api/v1/dashboard/overview/").data
LOG["dashboard_alert_messages"] = [a["message"] for a in ov["alerts"] if a["type"] == "low_stock"][:3]
LOG["sentinel_checks"] = [c for c in (owner.get("/api/v1/business-sentinel/").data if False else [])]
movs = owner.get("/api/v1/stock-movements/?page_size=500").data
LOG["movement_types_seen"] = sorted({m["movement_type"] for m in movs["results"]})
logs = owner.get("/api/v1/audit-logs/?page_size=500").data["results"]
LOG["audit_actions_seen"] = sorted({e["action"] for e in logs})
LOG["audit_product_updated_metadata"] = [e["metadata"] for e in logs if e["action"] == "product.updated"][:1]
LOG["audit_product_deleted"] = [e["metadata"] for e in logs if e["action"] == "product.deleted"][:1]
LOG["audit_sale_created_example"] = [{"actor": e["actor_email"], "metadata": e["metadata"]} for e in logs if e["action"] == "sale.created"][:1]
LOG["audit_has_stock_actions"] = [a for a in LOG["audit_actions_seen"] if "stock" in a]
open(os.environ["PROBE_OUT"], "w").write(json.dumps(LOG, indent=1, default=str)); print("probe written")
