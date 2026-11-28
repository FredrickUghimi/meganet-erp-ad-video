# Inventory tutorial: voiceover and scene plan

Know what you have, and get warned before it runs out. 82.4 s, 1280x720, 30 fps. Voice: en-NG-AbeoNeural, 190 words.
Scene length = max(planned, narration + 0.4 s lead + 1 s). Narration fits every scene (table at the bottom).

| # | Start | Scene | Narration (one line per sentence) | Caption | Screen |
|---|-------|-------|-----------------------------------|---------|--------|
| 0 | 0:00 | Title | Inventory, in Mega-Net ERP Cloud. | Know what you have. Get warned first. | drawn |
| 1 | 0:05 | Problem | You find out you are out of stock when a customer is already waiting. | Out of stock, customer waiting | drawn |
| 2 | 0:12 | Stock levels | Your product list shows how much of each item is in stock. / A Low Stock badge marks anything at or below its reorder level. | Stock level for every product / Low Stock badge | real (Products & Services) |
| 3 | 0:22 | Add a product, purchase | To add a product, type the level where you want a warning. / It starts with zero in stock, until you record a purchase from your supplier. / Leave the level at zero, and that product never raises a warning. | Set a reorder level / A purchase puts stock up / Level 0 means no warning | real (New Product form, New Purchase, product list) |
| 4 | 0:37 | Sales | Each sale takes stock down. / The app refuses a sale for more than you have. / And when a sale brings a product to its reorder level, the warning is raised. | Each sale takes stock down / No selling what you don't have / Warning at the reorder level | real (New Sale, the refusal message, product list) |
| 5 | 0:51 | Where the warning shows | The dashboard lists every product that is low, and repeats it in the business alerts. / Owners and stock managers also get a notification, in the bell at the top. | Dashboard and Business Alerts / A notification in the bell | real (dashboard cards, bell panel) |
| 6 | 1:04 | Report | The inventory report shows what is low, how much stock you hold, and its value at average cost. / The app warns you. Ordering more is still up to you. | Inventory report / It warns. You reorder. | real (Inventory Report) |
| 7 | 1:15 | Close | Set your levels once, and let the app watch your stock. / Learn more at meganet software dot com dot N G. | Set levels once / meganetsoftware.com.ng | drawn summary card |

Narration vs scene length (seconds, from voice_timings.json): 0: 2.74/5.00, 1: 3.56/7.00, 2: 6.77/10.00, 3: 11.25/15.00, 4: 8.48/14.00, 5: 9.12/13.00, 6: 9.06/11.00, 7: 6.41/7.41.

## Claims and where each comes from
| Claim in the video | Source |
|---|---|
| Product list shows stock per product | web `src/pages/ProductsListPage.tsx` ("In stock" column) |
| Low Stock badge at or below the reorder level | `ProductsListPage.tsx` `isLowStock` (reorder > 0 and quantity <= reorder, tracked); probe `threshold` |
| Reorder level is typed when adding a product ("Reorder alert at") | `ProductsListPage.tsx` form; `apps/inventory/models.py` `reorder_level` |
| New product starts with zero stock; a purchase raises it | `apps/inventory/serializers.py` (quantity read-only); `ProductsListPage.tsx` hint text; probe `create_with_quantity_in_body` |
| Reorder level 0 = no warning | `apps/dashboard/services.py` `low_stock_alerts` (`reorder_level__gt=0`); probe `reorder_0_at_zero_stock` |
| Each sale takes stock down | `apps/sales/services.py` `create_sale` -> `reduce_stock_for_sale`; capture_log (Large 6 -> 4) |
| App refuses a sale for more than you have | `apps/inventory/services.py` `check_stock_available`; the message on screen is the app's own |
| Warning raised when a sale brings stock to the level | `apps/notifications/hooks.py` `has_crossed_reorder_level`; probe `threshold` |
| Dashboard Low Stock Alerts + Business Alerts | `apps/dashboard/services.py` `low_stock_alerts`, `business_alerts`; web `LowStockAlerts.tsx` |
| Notification for owners and stock managers, not the seller | `apps/notifications/services.py` (`INVENTORY_READ_FLAGS`), hooks `exclude_user=actor`; probe `permissions` |
| Inventory report: what is low, stock held, value at average cost | `apps/reports/services.py` `inventory_report`; web `InventoryReportPage.tsx` |
| The app does not reorder for you | no purchase-order or reorder-suggestion code in either repository (grep) |

Real screens: every web screen in scenes 2-6 is a screenshot of the real front end on the real backend (see capture.mjs). Drawn: title, problem, closing card, and the highlight boxes and pills laid over the screenshots.
