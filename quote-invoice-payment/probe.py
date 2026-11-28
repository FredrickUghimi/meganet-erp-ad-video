"""Evidence run (not part of the video): exercises the REAL API of the throwaway demo backend and records what the
code really does, including the risks. Uses its own customers (B..F) so the video's customer A is untouched.
env: TOKEN_FILE (outside the repo; owner, sales-staff, inventory-manager tokens)  OUT: evidence/api_probe.json
No tokens are written to the output."""
import json, os, urllib.request, urllib.error, pathlib
API = "http://127.0.0.1:8000/api/v1"
owner, sales, stock = open(os.environ["TOKEN_FILE"]).read().split()
HERE = pathlib.Path(__file__).resolve().parent
log = {}

def call(tok, method, path, body=None, raw=False):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Token " + tok, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            data = r.read()
            return r.status, (data if raw else (json.loads(data) if data else None)), r.headers
    except urllib.error.HTTPError as e:
        data = e.read()
        try: return e.code, json.loads(data), e.headers
        except Exception: return e.code, data[:200].decode(errors="replace"), e.headers

def rec(key, st, body): log[key] = {"status": st, "body": body}; return body

_n = [0]
def customer(name):
    _n[0] += 1
    return call(owner, "POST", "/customers/", {"name": name, "phone": f"555 02{_n[0]:02d}", "email": f"probe{_n[0]}@demo.example"})[1]["id"]
def prod(sku): return next(p for p in call(owner, "GET", "/products/?page_size=50")[1]["results"] if p["sku"] == sku)
def stock_of(sku): return prod(sku)["quantity_on_hand"]
def balance(cid): return call(owner, "GET", f"/customers/{cid}/")[1]["balance"]
def quote(cid, lines, **extra):
    st, b, _ = call(sales, "POST", "/quotations/", {"customer": cid, "quotation_date": "2026-11-28", "valid_until": "2026-12-28", "lines": lines, **extra})
    assert st == 201, (st, b); return b
DWS, DWL, DS = prod("DW-S")["id"], prod("DW-L")["id"], prod("DS-1")["id"]

# --- A. happy path with a deposit, statuses, stock, receipt, balance
cid = customer("Sample Customer B Ltd")
q = quote(cid, [{"product": DWS, "quantity": "4", "unit_price": "25.00"}, {"product": DS, "quantity": "1", "unit_price": "120.00"}], notes="probe")
log["A_quote_created"] = {"number": q["quotation_number"], "status": q["status"], "total": q["total_amount"], "line_totals": [l["line_total"] for l in q["lines"]]}
rec("A_accept_from_draft_allowed", *call(sales, "POST", f"/quotations/{q['id']}/accept/")[:2])  # draft -> accepted (skips sent)
q2 = quote(cid, [{"product": DWS, "quantity": "4", "unit_price": "25.00"}, {"product": DS, "quantity": "1", "unit_price": "120.00"}])
rec("A_send", *call(sales, "POST", f"/quotations/{q2['id']}/send/")[:2])
rec("A_send_again", *call(sales, "POST", f"/quotations/{q2['id']}/send/")[:2])
rec("A_convert_while_sent", *call(sales, "POST", f"/quotations/{q2['id']}/convert-to-invoice/", {})[:2])
rec("A_accept", *call(sales, "POST", f"/quotations/{q2['id']}/accept/")[:2])
rec("A_reject_after_accept", *call(sales, "POST", f"/quotations/{q2['id']}/reject/")[:2])
st, b, h = call(sales, "GET", f"/quotations/{q2['id']}/pdf/", raw=True)
log["A_quotation_pdf"] = {"status": st, "content_type": h.get("Content-Type"), "bytes": len(b), "starts_with": b[:5].decode(errors="replace")}
stock_before, bal_before = stock_of("DW-S"), balance(cid)
rec("A_convert_over_total", *call(sales, "POST", f"/quotations/{q2['id']}/convert-to-invoice/", {"amount_received": "999.00"})[:2])
log["A_after_failed_convert"] = {"quotation_status": call(sales, "GET", f"/quotations/{q2['id']}/")[1]["status"], "stock_unchanged": stock_of("DW-S") == stock_before, "balance": balance(cid)}
st, inv, _ = call(sales, "POST", f"/quotations/{q2['id']}/convert-to-invoice/", {"amount_received": "100.00", "due_date": "2026-12-12"})
log["A_convert"] = {"status": st, "invoice": {k: inv[k] for k in ("invoice_number", "total_amount", "amount_paid", "balance_due", "payment_status", "issue_date", "due_date", "source_quotation")}, "lines": [(l["product_name"], l["quantity"], l["unit_price"], l["line_total"]) for l in inv["lines"]]}
log["A_after_convert"] = {"quotation": {k: call(sales, "GET", f"/quotations/{q2['id']}/")[1][k] for k in ("status", "converted_invoice_id")}, "stock_before": stock_before, "stock_after": stock_of("DW-S"), "balance_before": bal_before, "balance_after": balance(cid)}
rec("A_convert_twice", *call(sales, "POST", f"/quotations/{q2['id']}/convert-to-invoice/", {})[:2])
rec("A_edit_quotation_patch", *call(sales, "PATCH", f"/quotations/{q2['id']}/", {"notes": "x"})[:2])
rec("A_edit_quotation_put", *call(sales, "PUT", f"/quotations/{q2['id']}/", {"notes": "x"})[:2])
rec("A_delete_quotation", *call(sales, "DELETE", f"/quotations/{q2['id']}/")[:2])
rec("A_edit_invoice_patch", *call(sales, "PATCH", f"/invoices/{inv['id']}/", {"notes": "x"})[:2])
rec("A_delete_invoice", *call(sales, "DELETE", f"/invoices/{inv['id']}/")[:2])
st, rl, _ = call(sales, "GET", "/receipts/?page_size=50")
log["A_receipts"] = [(r["receipt_number"], r["amount"], r["customer_name"]) for r in rl["results"] if r["customer_name"] == "Sample Customer B Ltd"]
st, jl, _ = call(owner, "GET", "/journal-entries/?page_size=5")
log["A_journal_newest"] = [(j.get("reference"), j.get("memo")) for j in jl["results"][:2]] if st == 200 else {"status": st}
# a normal on-account payment (what the web Payments screen does)
st, p1, _ = call(sales, "POST", "/payments/", {"direction": "from_customer", "customer": cid, "amount": "50.00", "payment_date": "2026-11-28", "method": "Cash"})
log["A_payment_on_account"] = {"status": st, "related_sale": p1.get("related_sale") if st == 201 else p1}
inv_now = call(sales, "GET", f"/invoices/{inv['id']}/")[1]
log["A_invoice_after_on_account_payment"] = {k: inv_now[k] for k in ("amount_paid", "balance_due", "payment_status")}
log["A_customer_balance_after_on_account_payment"] = balance(cid)
rcpts = call(sales, "GET", "/receipts/?page_size=50")[1]["results"]
log["A_receipt_for_that_payment"] = [(r["receipt_number"], r["amount"]) for r in rcpts if r["customer_name"] == "Sample Customer B Ltd"]
# linked payment (API only: no web field)
st, big, _ = call(sales, "POST", "/payments/", {"direction": "from_customer", "customer": cid, "related_sale": inv["sale"], "amount": "9999.00", "payment_date": "2026-11-28", "method": "Cash"})
log["A_linked_payment_too_large"] = {"status": st, "body": big}
st, p2, _ = call(sales, "POST", "/payments/", {"direction": "from_customer", "customer": cid, "related_sale": inv["sale"], "amount": "120.00", "payment_date": "2026-11-28", "method": "Cash"})
inv_now = call(sales, "GET", f"/invoices/{inv['id']}/")[1]
log["A_linked_payment_rest"] = {"status": st, "invoice": {k: inv_now[k] for k in ("amount_paid", "balance_due", "payment_status")}, "customer_balance": balance(cid)}
st, p3, _ = call(sales, "POST", "/payments/", {"direction": "from_customer", "customer": cid, "amount": "30.00", "payment_date": "2026-11-28", "method": "Cash"})
log["A_overpay_on_account"] = {"status": st, "customer_balance_after": balance(cid), "note": "negative = customer has credit"}
st, pl, _ = call(sales, "GET", "/payments/")
log["A_sales_staff_reads_payments"] = st

# --- B. rounding
cid2 = customer("Sample Customer C Ltd")
qr = quote(cid2, [{"product": DS, "quantity": "0.33", "unit_price": "10.05"}, {"product": DS, "quantity": "1.5", "unit_price": "0.01"}, {"product": DS, "quantity": "3", "unit_price": "0.335"}] if False else
           [{"product": DS, "quantity": "0.33", "unit_price": "10.05"}, {"product": DS, "quantity": "1.50", "unit_price": "0.01"}])
log["B_rounding"] = {"lines": [(l["quantity"], l["unit_price"], l["line_total"]) for l in qr["lines"]], "total": qr["total_amount"], "raw": "0.33*10.05=3.3165 -> 3.32 ; 1.50*0.01=0.015 -> 0.02 (half up)"}
st, b, _ = call(sales, "POST", "/quotations/", {"customer": cid2, "quotation_date": "2026-11-28", "lines": [{"product": DS, "quantity": "1", "unit_price": "0.335"}]})
log["B_three_decimal_price"] = {"status": st, "body": b}
st, b, _ = call(sales, "POST", "/quotations/", {"customer": cid2, "quotation_date": "2026-11-28", "lines": [{"product": DS, "quantity": "1", "unit_price": "10.00", "tax": "5", "discount": "1"}], "tax": "7.5", "discount": "10"})
log["B_tax_discount_fields_ignored"] = {"status": st, "total": b.get("total_amount") if st == 201 else b, "has_tax_field": "tax" in (b if st == 201 else {})}

# --- C. stock: quotation does not move stock, conversion does, insufficient stock refused (transaction rolls back)
cid3 = customer("Sample Customer D Ltd")
s0 = stock_of("DW-L")
qs = quote(cid3, [{"product": DWL, "quantity": "5", "unit_price": "60.00"}])
log["C_stock_after_quote"] = {"before": s0, "after": stock_of("DW-L")}
call(sales, "POST", f"/quotations/{qs['id']}/accept/")
qbig = quote(cid3, [{"product": DWL, "quantity": "9999", "unit_price": "60.00"}]); call(sales, "POST", f"/quotations/{qbig['id']}/accept/")
st, b, _ = call(sales, "POST", f"/quotations/{qbig['id']}/convert-to-invoice/", {})
log["C_convert_without_enough_stock"] = {"status": st, "body": b, "quotation_status_after": call(sales, "GET", f"/quotations/{qbig['id']}/")[1]["status"]}
st, inv3, _ = call(sales, "POST", f"/quotations/{qs['id']}/convert-to-invoice/", {})
log["C_convert_no_deposit"] = {"status": st, "payment_status": inv3.get("payment_status"), "stock_after": stock_of("DW-L"), "customer_balance": balance(cid3), "due_date_default": inv3.get("due_date"), "issue_date": inv3.get("issue_date")}

# --- D. permissions: a role with no sales rights
for name, tok in (("inventory_manager", stock),):
    for label, method, path, body in [("list_quotations", "GET", "/quotations/", None), ("create_quotation", "POST", "/quotations/", {"customer": cid, "quotation_date": "2026-11-28", "lines": [{"product": DS, "quantity": "1", "unit_price": "1"}]}),
                                      ("list_invoices", "GET", "/invoices/", None), ("record_payment", "POST", "/payments/", {"direction": "from_customer", "customer": cid, "amount": "1", "payment_date": "2026-11-28"}),
                                      ("list_receipts", "GET", "/receipts/", None)]:
        st, b, _ = call(tok, method, path, body); log[f"D_{name}_{label}"] = {"status": st, "body": b}
# sales role cannot see the audit trail
st, b, _ = call(sales, "GET", "/audit-logs/"); log["D_sales_staff_audit_logs"] = {"status": st, "body": b}
# convert needs can_record_sales, create/send/accept need can_manage_quotations: both held by sales_staff; owner too
st, b, _ = call(sales, "POST", "/messaging/email/send/", {"recipient_type": "customer", "recipient_id": cid, "subject": "Quotation", "body": "x"})
log["D_email_send_as_sales_staff"] = {"status": st, "body": b}
st, b, _ = call(owner, "POST", "/messaging/email/send/", {"recipient_type": "customer", "recipient_id": cid, "subject": "Quotation", "body": "x"})
log["D_email_send_as_owner_default_setup"] = {"status": st, "body": b}

# --- E. CRM: a won deal
st, pipes, _ = call(owner, "GET", "/crm/pipelines/")
log["E_pipelines"] = {"status": st, "stages": [s["name"] for s in (pipes["results"][0].get("stages") or [])] if st == 200 and pipes.get("results") else pipes}
cid4 = customer("Sample Customer E Ltd")
st, opp, _ = call(owner, "POST", "/crm/opportunities/", {"name": "Demo deal", "customer": cid4})
log["E_create_opportunity"] = {"status": st, "body": opp if st != 201 else {"id": opp["id"], "status": opp.get("status"), "stage": opp.get("stage_name") or opp.get("stage")}}
if st == 201:
    qe = quote(cid4, [{"product": DWS, "quantity": "2", "unit_price": "25.00"}])
    log["E_link"] = call(owner, "POST", f"/crm/opportunities/{opp['id']}/link-quotation/", {"quotation": qe["id"]})[:2]
    call(sales, "POST", f"/quotations/{qe['id']}/send/")
    log["E_after_send"] = (lambda o: {"status": o.get("status"), "stage": o.get("stage_name") or o.get("stage")})(call(owner, "GET", f"/crm/opportunities/{opp['id']}/")[1])
    call(sales, "POST", f"/quotations/{qe['id']}/accept/")
    log["E_after_accept"] = (lambda o: {"status": o.get("status"), "stage": o.get("stage_name") or o.get("stage")})(call(owner, "GET", f"/crm/opportunities/{opp['id']}/")[1])
    call(sales, "POST", f"/quotations/{qe['id']}/convert-to-invoice/", {})
    log["E_after_convert"] = (lambda o: {"status": o.get("status"), "stage": o.get("stage_name") or o.get("stage")})(call(owner, "GET", f"/crm/opportunities/{opp['id']}/")[1])

# --- F. audit trail
st, a, _ = call(owner, "GET", "/audit-logs/?page_size=200")
counts = {}
for e in a["results"]: counts[e["action"]] = counts.get(e["action"], 0) + 1
log["F_audit_actions"] = {k: v for k, v in sorted(counts.items()) if any(s in k for s in ("quotation", "invoice", "payment", "receipt", "sale", "opportunity"))}
sample = next((e for e in a["results"] if e["action"] == "quotation.converted"), None)
log["F_sample_converted_event"] = {k: sample.get(k) for k in ("action", "actor_email", "object_type", "object_repr", "metadata")} if sample else None
(HERE / "evidence" / "api_probe.json").write_text(json.dumps(log, indent=1, default=str))
print(json.dumps(log, indent=1, default=str))
