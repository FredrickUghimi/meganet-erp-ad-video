# Supplier Statements tutorial: voiceover and scene plan

"See exactly what you owe each supplier." 67.3 s, 1280x720, 30 fps. Voice: en-NG-AbeoNeural, 149 words.
Scene length = max(planned, 0.4 s lead + narration + 1 s). Narration fits every scene (table below).

| # | Start | Scene | Narration (one line per sentence) | Caption | Screen |
|---|-------|-------|-----------------------------------|---------|--------|
| 0 | 0:00 | Title | Supplier statements, in Mega-Net ERP Cloud. | See exactly what you owe each supplier | drawn |
| 1 | 0:04.5 | Problem | Your supplier says you owe more than you think. / And nobody can prove who is right. | Supplier: "You owe me more" / Nobody can prove it | drawn |
| 2 | 0:11.5 | Open the supplier | Open the supplier. Balance Owed shows what you owe them today. / Then click Statement. | Balance Owed: what you owe today / Click Statement | real (supplier page) |
| 3 | 0:20.5 | Read the lines | The statement lists every purchase, payment and return, in date order. / Read it line by line: what you bought, what you paid, and what you returned. | Every line, in date order / Bought, paid, returned | real (statement, left half zoomed) |
| 4 | 0:32.5 | Running and closing balance | After each line, the running balance goes up or down. / At the end, the closing balance is the figure you owe. / It matches Balance Owed, and Money You Owe on the dashboard. | Running balance after each line / Closing balance / Same figure everywhere | real (statement right half zoomed; supplier page; dashboard) |
| 5 | 0:45.5 | Period and agreeing a figure | Want a different time? Choose a period. / Earlier entries are carried in as the opening balance. / To agree the figure, read the lines out to your supplier, or take a screenshot. / Owners, admins and accountants can open statements. | Choose a period / Opening balance carried in / Read it out, or take a screenshot / Owners, admins, accountants | real (period box, custom-range statement, statement) + drawn roles card |
| 6 | 1:00.95 | Close | Know exactly what you owe each supplier. / Learn more at meganet software dot com dot N G. | Know what you owe each supplier / meganetsoftware.com.ng | drawn summary card |

Narration vs scene length (seconds, voice_timings.json; scene = max(planned, 0.4 + narration + 1)): 0: 2.74/4.50, 1: 4.28/7.00, 2: 5.46/9.00, 3: 8.55/12.00, 4: 9.48/13.00, 5: 14.05/15.45, 6: 4.99/6.39. Total 67.33 s.

## Claims and where each comes from
| Claim in the video | Source |
|---|---|
| The supplier page shows Balance Owed | web `SupplierDetailPage.tsx` ("Balance Owed" card = `supplier.balance`); backend `suppliers/services.py supplier_balance` |
| The supplier page has a Statement link | web `SupplierDetailPage.tsx` line 81 (`/suppliers/:id/statement`); capture_log `supplier_page` |
| The statement lists purchases, payments and returns in date order | backend `reports/services.py supplier_statement` / `_party_statement` (orders by entry date, then entry id); capture_log `statement_default`; api_probe `story` |
| Purchase = owed goes up; payment or return = owed goes down; running balance after each line | `_party_statement` (running balance = owed so far); capture_log (700, 400, 840, 730, 330) |
| Closing balance 330.00 = Balance Owed = Money You Owe | capture_log `statement_default`, `supplier_page`, `dashboard`, `payables`; api_probe `story` (balance, dashboard and Payables all 330.00) |
| You can choose a period; the opening balance carries in | web `PeriodSelector.tsx` (presets + Custom range with start/end date); backend `reports/periods.py resolve_range`; capture_log `statement_custom` (15 Nov to 29 Nov: opening 840.00, closing 330.00) |
| Read it out or take a screenshot | the statement is an on-screen table only: no print, PDF, CSV, email or WhatsApp action on it (web `PartyStatementView.tsx`, `StatementTable.tsx`; api_probe `export_style_endpoints` 404, `export_by_format_param` JSON) |
| Owners, admins and accountants can open statements | backend `reports/views.py` (`CanViewAccounting`); web `App.tsx` (`RequirePermission can_view_accounting`); api_probe `role_flags`, `role_access` (owner, admin, accountant 200; every other default role 403) |

Real screens: every screen in scenes 2-5 is a crop of a screenshot of the real front end on the real backend (capture.mjs), some stitched (table header + rows, label + number) from the same screenshot. Drawn: title, problem and closing cards, the "who can open" card, the highlight boxes, pills, row tags (Bought/Paid/Returned and Opening/Closing balance) and captions laid over the screenshots.
