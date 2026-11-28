# Quote, Invoice, Payment tutorial (Mega-Net ERP Cloud): script, findings, claims

Video: `quote_invoice_payment_tutorial_voiced.mp4` (1280x720, 30 fps, libx264 crf 18, AAC; **77.2 s**). Voice `en-NG-AbeoNeural` (edge-tts), no music. Narration 183 words.
No country name or currency symbol is spoken or shown. Sources read: `mega-net-erp-cloud` @ 29e00f2, `mega-net-erp-cloud-web` @ 508f801 (v1.35.0).
Evidence from a real run (throwaway PostgreSQL database, real Django backend, real Vite front end): `evidence/api_probe.json` (`probe.py`), `evidence/capture_log.json` (`capture.mjs`), `evidence/*.png`, `evidence/quotation-downloaded.pdf`.

## Narration by scene (scene length = max(planned, narration + 1 s); every narration fits)
| # | Time | Narration | Caption | Visual |
|---|---|---|---|---|
| 0 | 0:00 | Quote, invoice, payment, in Mega-Net ERP Cloud. | Quote. Invoice. Payment. | Drawn title |
| 1 | 0:05 | Quotes get sent in chat. Invoices get typed again from scratch. And nobody is sure who has paid. | Quotes in chat. Invoices retyped. / Who has paid? | Drawn |
| 2 | 0:13 | Start with a new quotation. Pick the customer, add your products and services, and the total works itself out. Add a note and a valid until date if you want. | New quotation: customer, items, total / Notes and a valid-until date | REAL New Quotation form, REAL saved draft |
| 3 | 0:24 | Press Send to Customer to mark it sent, and download the P D F to share however you like. The app does not email it for you. When the customer says yes, press Mark Accepted. | Send to Customer, then share the PDF / Customer says yes: Mark Accepted | REAL "Sent" page header; PDF page rendered by the app's own renderer; drawn text card; REAL "Accepted" page with the Convert form |
| 4 | 0:37 | Now convert it to an invoice with one action. Every line carries over, so nothing is retyped, and stock is reduced at the same time. Here the customer pays a deposit, so the invoice shows partly paid. | One action: quotation becomes invoice / Deposit taken: partly paid | REAL filled Convert form; REAL resulting invoice (Partially Paid, Paid 150.00, Balance Due 340.00, same 3 lines) |
| 5 | 0:50 | When the rest arrives, record a payment with the method used. A receipt is issued automatically. | Record the payment / A receipt is issued automatically | REAL New Payment form + Payments list; REAL receipt page + Receipts list |
| 6 | 0:59 | Open the customer to see the balance. After the invoice, it showed what was owed. After the payment, it showed zero. | After the invoice: balance owed / After the payment: zero | REAL "Balance Owed" card cropped from three real customer pages (0.00, 340.00, 0.00); drawn arithmetic strip |
| 7 | 1:09 | Every step is logged for the owner to review. Learn more at meganet software dot com dot N G. | meganetsoftware.com.ng | Drawn list of the six real audit actions + URL |

Chapters: 0:00 Intro, 0:05 The problem, 0:13 New quotation, 0:24 Send and accept, 0:37 Convert to invoice, 0:50 Payment and receipt, 0:59 Customer balance, 1:09 Audit trail and close.

## Every claim the video makes, and where it comes from
| Claim | Source (file / function) | Verified live |
|---|---|---|
| Quotation: customer, products and services, total computed, note, valid-until date | web `pages/NewQuotationPage.tsx`; backend `apps/documents/serializers.py` `QuotationWriteSerializer.create` (total = sum of rounded line totals) | yes, 490.00 |
| Send to Customer "marks it sent" and the app does not email it | `apps/documents/views.py` `QuotationViewSet._transition` (only sets status, audit event, CRM signal; no mail call); web `QuotationDetailPage.tsx` (button only calls `sendQuotation`) | status flipped to Sent; no mail |
| Download the PDF | `QuotationViewSet.pdf` + `apps/documents/pdf.py`; web `downloadPdf` | `quotation-downloaded.pdf`, 200 `application/pdf` |
| Mark Accepted | `QuotationViewSet.accept` (from draft or sent) | yes |
| Convert with one action, lines carry over, stock reduced | `QuotationViewSet.convert_to_invoice`: one `transaction.atomic()` around `services.create_invoice` (-> `apps/sales/services.create_sale`: journal posting, stock reduction, SaleLines) and the status change to converted | stock 100 -> 96 for 4 units; invoice lines identical to quotation lines |
| Deposit at conversion -> "partly paid" | `QuotationConvertSerializer.amount_received`; `Invoice.payment_status` (`apps/documents/models.py`) | Paid 150.00 / Balance Due 340.00 / Partially Paid |
| Record a payment with a method; receipt issued automatically | `apps/payments/views.py` `PaymentViewSet.perform_create` -> `documents_services.issue_receipt`; web `PaymentsPage.tsx` | RCT-000002, 340.00, Bank Transfer |
| Customer balance owed, then zero | `apps/customers/services.customer_balance`; web `CustomerDetailPage.tsx` ("Balance Owed") | 0.00 -> 340.00 -> 0.00 |
| Every step is logged | `record_audit_event` in `QuotationViewSet` (`quotation.created/send/accept/converted`) and `PaymentViewSet` (`payment.created`, `receipt.issued`) | the six events appear in the audit trail (`capture_log.json`) |

Not claimed anywhere: email or WhatsApp sending, online payment, payment links, reminders, recurring invoices, tax, discounts, "overdue" status, invoice "paid" status after the final payment (see below).

## What the flow really does (from the code, confirmed by running it)
- **Quotation**: fields = customer, date, valid-until (optional), notes (max 500), lines (product/service, quantity, unit price; unit price is pre-filled from the catalog and can be changed). **No tax and no discount fields** (sending `tax`/`discount` is silently ignored: total stayed 10.00). Number `QUO-000001` (per organization sequence, row-locked). Immutable after creation: only `status` changes.
- **Statuses**: draft -> sent -> accepted -> converted, or rejected. Allowed: send (draft only), accept (draft or sent, so "sent" can be skipped), reject (draft or sent), convert (accepted only). Anything else returns 400 with a plain message (e.g. "Cannot send a quotation with status 'sent'.").
- **Sending**: status flip + PDF download only. The Messaging Centre exists (`/messaging/email/send/`) but it sends a plain-text email to a customer, is **not connected to the quotation Send button**, attaches nothing, is off per organization until switched on, and returns 503 "Email sending is not configured on this server." on this setup. No WhatsApp code anywhere in the backend.
- **PDF**: `GET /quotations/{id}/pdf/` (also invoices and receipts), xhtml2pdf, business name/address/phone, lines, total, notes. No tax or discount lines.
- **Conversion**: one transaction. Creates a Sale (books: money received or amount owed by the customer, sales revenue, and for stock items cost of goods sold and stock), the Invoice, a receipt if a deposit was entered, and marks the quotation converted. Lines are copied as a snapshot. **Stock is reduced** (services have none). Invoice issue date = the quotation date (not today); due date defaults to the quotation date if not given. A failed conversion (e.g. not enough stock, deposit above total) rolls back everything: the quotation stays accepted.
- **Invoice numbering**: `INV-000001`, sequential per organization. Receipts `RCT-000001`.
- **Invoice statuses**: only `unpaid`, `partially_paid`, `paid` (computed). **There is no "overdue" status** and no reminder job for invoices (a notification kind `invoice_overdue` exists in the enum but nothing creates it).
- **Payments**: amount, date, method (preset list: Cash, Bank Transfer, POS, USSD, Mobile Money, Cheque, Other), received-into account (pre-selected when there is only one). Partial payments are allowed. Each customer payment automatically issues a receipt (with its own number and PDF).
- **Customer balance**: sales total - received at sale - all customer payments - credit-note returns.
- **CRM**: if the quotation is linked to an opportunity: Send moves it to "Quotation sent", Accept to "Negotiation", Convert closes it as **Won** (once; never overrides a deal someone already won/lost; failures in CRM never block the invoice). Confirmed live (E_* in `api_probe.json`). Not shown in the video.
- **Roles**: create/send/accept/reject quotation = `can_manage_quotations`; convert, create invoice = `can_record_sales`; payments = `can_record_payments`; reading = any sales flag or `can_view_documents`; receipts list = any member. Sales Staff/Cashier holds the first three. Audit trail = `can_view_audit_log` (Sales Staff gets 403).

## Differences from the brief's beliefs (code wins)
1. **"Quotation created, sent, accepted and converted in one transactional step"**: only the *conversion* is one transactional step. Create, send and accept are separate actions.
2. **"Sent" is a label, not a sending.** No email, no WhatsApp; the user downloads the PDF and shares it. (A separate plain-text Messaging Centre exists but is not wired to quotations and is off by default.)
3. **Partial payments** work, but **the web Payments screen records a payment "on account"** (no invoice link: `PaymentPayload` omits `related_sale`). The invoice therefore does **not** change when that payment is recorded. Real run: after the 340.00 payment the customer balance is 0.00 but the invoice still says Partially Paid, Paid 150.00, Balance Due 340.00 (`evidence/invoice-after-second-payment.png`), and the customer page's "Recent Sales" table still shows Balance due 340.00. Only the API (`related_sale`) links a payment to an invoice; then the invoice becomes `paid` (confirmed in `api_probe.json`: `A_linked_payment_rest`) and a payment above the amount still owed is refused with "This payment of 9999.00 is more than the 120.00 still owed on this invoice." **Consequence for the video:** the partial payment shown is the *deposit entered at conversion* (invoice shows partly paid, with receipt); the rest is a Payments-screen entry (receipt, balance to zero). The video never claims the invoice turns "paid", and does not show the invoice after the second payment. **This is a product gap worth fixing** (no web way to settle an invoice and see it Paid).
4. **No tax, no discount** on quotations or invoices. The brief listed both as things a quotation might have; the code has neither.
5. **No overdue status** and no reminders.
6. **Receipt**: yes, one per deposit and one per payment, with a PDF. Receipt for the deposit is issued at conversion.
7. **Customer balance** updates: yes, on the customer page and statement.
8. **Step with no web screen:** linking a payment to a specific invoice (API only). Everything else shown in the video has a web screen.

## Risks found (confirmed by running them)
- **Convert twice**: refused, 400 "Only an accepted quotation can be converted to an invoice." (status is checked; a rare race of two simultaneous clicks is not locked in the view, `get_object()` has no `select_for_update`, but the web button disables while converting.) Not tested concurrently: **could not confirm** double-click race outcome.
- **Edit a converted quotation**: impossible. No PUT/PATCH/DELETE on quotations or invoices (405); Django admin is read-only. Errors are fixed by new documents or a Sales Return.
- **Delete an invoice with payments**: impossible (405 on DELETE; payments, sales, journal entries are PROTECTed and immutable).
- **Payment larger than the amount due**: linked to an invoice (API): refused (400, message above). **On account (what the web does): allowed**; the balance goes negative (customer credit): real run -80.00 after a 30.00 over-payment. Converting with a deposit above the total: refused ("Amount received cannot exceed the sale total.").
- **Rounding**: each line = quantity x unit price rounded half-up to 2 decimals; total = sum of rounded lines (0.33 x 10.05 = 3.3165 -> 3.32; 1.50 x 0.01 = 0.015 -> 0.02; total 3.34). Prices above 2 decimals are refused. Same code on screen, PDF and books.
- **Tax**: none.
- **Not enough stock** at conversion: refused ("Only 50.00 of 'Demo Widget Large' in stock; cannot sell 9999.00."), nothing saved, quotation stays accepted. A quotation itself never checks or moves stock.
- **Conversion date**: the invoice takes the *quotation's* date as its issue date; with no due date given, due = that date (looks due immediately, but nothing marks it overdue).
- **Without permission**: API returns 403 "Your role does not grant access to this resource." (Inventory Manager on quotations, invoices, payments; Sales Staff on the audit log). In the web app the sidebar hides Quotations/Invoices/Payments for such a role and opening `/quotations` shows the Dashboard (`evidence/no-permission-quotations.png`). Side observation: that same role's dashboard shows sales totals and recent transactions (a membership-level dashboard, not checked further).
- **Audit gaps**: conversion writes `quotation.converted` only (no separate `invoice.created`, and no `receipt.issued` for the deposit receipt, `sale.created` is not written either).

## Screens: what is real
- `screens/*.png` (13 desktop captures, 1500 px wide, sidebar expanded, Sales Staff login): the **real web front end** talking to the **real backend**, produced by clicking the real buttons (`capture.mjs`). Currency symbols stripped, version footer removed, fictional data only (Sample Customer A Ltd, Demo Widget, phone 555 0101).
- `screens/quotation_pdf.png`: the app's own PDF renderer (`render_pdf` + real `quotation.html` + real data), currency symbol blanked (`pdf_render.py`); the real "Download PDF" click also produced `evidence/quotation-downloaded.pdf`.
- **Drawn** (not screenshots): title, problem cards, the "Send to Customer" text card, the arithmetic strips, the audit list (its six items are asserted against the real audit events at render time), the closing card.
- Some frames crop the page and add orange highlight boxes. "Demo data" chip on scenes 2 to 6.

## Build
`SP=<scratch with venv> bash run_demo.sh` (resets DB, seeds, captures), then `OUT_DIR=screens python3 manage.py shell < pdf_render.py` (backend checkout), `probe.py` (evidence), `python3 -I voice.py $SP/voice`, `python3 -I render.py $SP`.
