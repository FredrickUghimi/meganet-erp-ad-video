# Customer and Supplier Balances tutorial: voiceover and scene plan

"Know who owes you and who you owe." 77.1 s, 1280x720, 30 fps. Voice: en-NG-AbeoNeural, 188 words. Scene = max(planned, 0.4 s lead + narration + 1 s).

| # | Start | Scene | Narration | Caption | Screen |
|---|-------|-------|-----------|---------|--------|
| 0 | 0:00 | Title + problem | Customer and Supplier Balances, in Mega-Net ERP Cloud. / Customers promise to pay. / Suppliers wait for their money. / And nobody sees the full picture. | Know who owes you and who you owe / ... | drawn |
| 1 | 0:10.2 | Customers list | Open Customers. The Balance owed column shows who owes you, and how much. / Customer C has paid in full, so the balance is zero. | Balance owed: who owes you / Paid in full: 0.00 | real (Name + Balance owed columns joined) |
| 2 | 0:19.6 | Biggest customer | Open the biggest one. / Balance Owed is what this customer still owes you today. | Open the biggest one / Balance Owed: still owed today | real (customer page: title + Balance Owed card only) |
| 3 | 0:26.6 | Suppliers list | Now open Suppliers. The same column shows who you owe. / Supplier A is owed the most. | Balance owed: who you owe / Supplier A is owed the most | real |
| 4 | 0:35.6 | Dashboard | The dashboard gives you the two totals at a glance. / Money Owed to You, and Money You Owe. | Two totals at a glance / Owed to you / You owe | real (two cards) |
| 5 | 0:43.6 | Reports | Open Reports. The first report lists everyone who owes you, biggest first. / The second lists everyone you owe, the same way. / Each amount is also split by how long it has been waiting. | Everyone who owes you, biggest first / ... / Split by how long it has waited | real (Receivables and Payables pages, columns joined) |
| 6 | 0:56.1 | Totals agree | And the totals agree. / Add up the customer balances and you get Money Owed to You. / Add up the supplier balances and you get Money You Owe. | The totals agree / ... | drawn panels using the real figures + real dashboard cards |
| 7 | 1:06.1 | Next + close | So follow up your biggest customer first, and plan supplier payments around what you owe. / Know who owes you, and who you owe. / Learn more at meganet software dot com dot N G. | Chase the biggest. Plan your payments. / ... / meganetsoftware.com.ng | drawn |

Narration vs scene length (s): 0: 8.76/10.16, 1: 8.08/9.48, 2: 3.93/7.00, 3: 5.77/9.00, 4: 4.98/8.00, 5: 11.04/12.44, 6: 7.00/10.00, 7: 9.63/11.03.

## Claims and where each comes from
| Claim | Source |
|---|---|
| The customer and supplier lists have a Balance owed column | web `CustomersListPage.tsx`, `SuppliersListPage.tsx` (`moneyColumn('Balance owed', ...)`); backend `customers/services.py customer_balance`, `suppliers/services.py supplier_balance`; capture_log `customers`, `suppliers` |
| A customer's page shows Balance Owed | web `CustomerDetailPage.tsx` (card = `customer.balance`); capture_log `customer_page` |
| Paid in full / settled shows 0.00 | capture_log `customer_balances`, `supplier_balances` (C = 0.00) |
| Dashboard shows Money Owed to You and Money You Owe | web `DashboardPage.tsx`; backend `dashboard/services.py receivables_summary/payables_summary`; capture_log `dashboard` |
| Reports list who owes / who you owe, biggest first, with a total | web `ReceivablesPage.tsx`, `PayablesPage.tsx`; backend `reports/services.py receivables_report/payables_report` (`rows.sort(... reverse=True)`); capture_log `receivables_rows`, `payables_rows` |
| Each amount is split by how long it has been waiting | same reports: columns 0-30 / 31-60 / 61-90 / 90+ days, age counted from the sale/purchase date (`_age_outstanding_invoices`); NOT from an invoice due date (probe `d2_aging_ignores_invoice_due_date`) |
| Totals agree | capture_log `ties`: 2,200.00+250.00+0.00 = 2,450.00 = Money Owed to You = Receivables total; 2,000.00+200.00+0.00 = 2,200.00 = Money You Owe = Payables total (capture stops if not) |
| Follow up the biggest customer / plan payments | advice only; no feature claimed |

Not claimed anywhere: reminders, automatic collection, statements by email, credit limit, overdue status/alerts, printing or exporting the reports (none exists: the two report pages have no export/print control; the list CSV export does not include the balance).

Real screens: scenes 1-5 are crops of screenshots of the real front end on the real backend (capture.mjs), with columns/rows joined (visible seam). Drawn: title/problem/closing cards, scene 6 panels (their numbers are the real captured figures; the small cards are real crops), highlight boxes, row tags (Owes a lot / Paid in full ...), pills, captions and the "Demo data" chip.
