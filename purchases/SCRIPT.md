# Purchases and Supplier Payments tutorial: voiceover and scene plan

"Buy from a supplier, raise your stock, and pay what you owe." 83.0 s, 1280x720, 30 fps. Voice: en-NG-AbeoNeural, 189 words.
Scene length = max(planned, 0.4 s lead + narration + 1 s). Narration fits every scene (table at the bottom).

| # | Start | Scene | Narration (one line per sentence) | Caption | Screen |
|---|-------|-------|-----------------------------------|---------|--------|
| 0 | 0:00 | Title | Purchases and supplier payments, in Mega-Net ERP Cloud. | Buy. Stock up. Pay what you owe. | drawn |
| 1 | 0:05 | Problem | You buy stock, and then forget what you owe your suppliers. | Stock bought, bill forgotten | drawn |
| 2 | 0:11 | Add a supplier | First, add your supplier. A name is enough. Phone and email are optional. / Your list shows the balance you owe each one. | Add a supplier / Balance owed per supplier | real (Suppliers) |
| 3 | 0:21 | Record a purchase | Record the purchase. Choose the supplier, then add each product with its quantity and cost. / Leave amount paid empty, to pay later. | Supplier, products, quantity, cost / Amount paid empty = pay later | real (New Purchase) |
| 4 | 0:33 | Stock and owed go up | Your stock goes up, and each product's average cost is updated. / On the dashboard, Money You Owe goes up by the full amount. / Nothing is paid yet, so your cash stays the same. | Stock and average cost go up / Money You Owe goes up / Cash unchanged | real (Inventory Report, Dashboard) |
| 5 | 0:46 | Pay the supplier | To pay, open Payments and choose payment to a supplier. / Enter the amount, and the account you pay from. / Money You Owe goes down, and so does your cash. / The payment counts against the supplier, not one particular purchase. | Payments: payment to a supplier / Amount and paid-from account / Owed and cash go down / Against the supplier, not one purchase | real (Payments, Dashboard, Payables) |
| 6 | 1:01 | A wrong purchase | A recorded purchase cannot be edited or deleted. / To send goods back, record a purchase return. / Choose to reduce what you owe, or take a cash refund. / Stock goes down, and what you owe is reduced. | No edit, no delete / Purchase return / Reduce what you owe, or cash refund / Stock down, owed down | real (Purchases, New Purchase Return, Dashboard) |
| 7 | 1:16 | Close | Know what you bought, and what you owe. / Learn more at meganet software dot com dot N G. | Know what you bought and owe / meganetsoftware.com.ng | drawn summary card |

Narration vs scene length (seconds, voice_timings.json): 0: 3.19/5.00, 1: 3.23/6.00, 2: 8.38/10.00, 3: 8.24/12.00, 4: 9.79/13.00, 5: 12.64/15.00, 6: 11.70/15.00, 7: 5.04/7.00.

## Claims and where each comes from
| Claim in the video | Source |
|---|---|
| A supplier needs only a name; phone, email, address optional | web `SuppliersListPage.tsx` (name `required`); backend `suppliers/models.py` |
| Suppliers list shows a balance owed | web `SuppliersListPage.tsx` "Balance owed"; backend `suppliers/services.py supplier_balance` |
| Purchase: supplier, date, product lines with quantity and unit cost, amount paid, paid-from account | web `NewPurchasePage.tsx`; backend `purchases/serializers.py` |
| Amount paid empty = nothing paid, the whole total is owed | `PurchaseWriteSerializer.validate/create` (paid 0 posts the whole total as owed); capture_log (Money You Owe 0 to 1,140) |
| A purchase raises stock and the weighted average cost | `inventory/services.py _receive_stock`; capture_log report (Small 12.00 to 13.11, Medium 20.00 to 20.80) |
| Money You Owe on the dashboard rises by the unpaid amount | `dashboard/services.py payables_summary`; web `DashboardPage.tsx`; capture_log |
| Cash unchanged when nothing is paid up front | capture_log dashboard (Cash & Bank 3,320.00 before and after) |
| Payments screen: "Payment to a supplier", amount, date, method, paid-from account | web `PaymentsPage.tsx` |
| Owed and cash go down after paying | capture_log dashboard (1,140 to 640; 3,320 to 2,820) |
| A payment counts against the supplier, not one purchase (web) | `PaymentsPage.tsx` has no purchase field and never sends `related_purchase`; Purchases list "Balance due" stays 1,140 after the payment (capture_log) |
| A recorded purchase cannot be edited or deleted | `purchases/views.py` (create/list/retrieve only, "Immutable once created"); api_probe PATCH/PUT/DELETE = 405 |
| Purchase return sends goods back; stock down, owed reduced; or cash refund | `documents/services.py post_purchase_return`; web `NewPurchaseReturnPage.tsx`; capture_log (owed 640 to 530, Medium 50 to 45) |
| (On screen only) average cost not changed by a return | `inventory/services.py reduce_stock_for_purchase_return` docstring; capture_log (Medium stays 20.80) |

Real screens: every web screen in scenes 2-6 is a screenshot of the real front end on the real backend (capture.mjs). Drawn: title, problem, closing card, the highlight boxes, pills and captions laid over the screenshots.
