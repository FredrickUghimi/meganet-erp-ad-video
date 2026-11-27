# Business Sentinel tutorial (Mega-Net ERP Cloud): script, findings, claims

Video: `business_sentinel_tutorial_voiced.mp4` (1280x720, 30 fps, libx264 crf 18, AAC; 67.75 s). Voice: `en-NG-AbeoNeural` (edge-tts), no music.
Narration is 150 words. No country or currency symbol is spoken or shown (the demo UI had its currency symbol stripped; see "Screens").

## What Business Sentinel does today (read from the code, not guessed)
Sources: `mega-net-erp-cloud` @ 29e00f2 (`apps/business_sentinel/*`, `apps/dashboard/*`, `apps/notifications/models.py`, `apps/ai_assistant/*`), `mega-net-erp-cloud-web` @ 508f801 (`src/pages/BusinessSentinelPage.tsx`, `src/components/dashboard/BusinessAlerts.tsx`).

**Five checks (`checks.py`, `ALL_CHECKS`), all read-only, existing data only:**
1. Unmatched cash/bank movement (critical): a Cash & Bank line not explained by a sale, purchase, expense, payment, return, bank opening balance or a reversal of one.
2. Credit sale with no invoice or receipt (info): a sale to a customer on file, not fully paid, with no invoice and no receipt.
3. Unusual journal entry (warning): amount above the business's own average + 3 standard deviations, or a rarely-used combination of accounts. Silent until there are at least 10 past entries.
4. Stale receivable (critical): customer owing for more than 60 days (configurable) who has never made a payment.
5. Unexplained stock drop (warning): tracked product's quantity on hand is lower than its stock-movement history explains.

**Behaviour:** on-demand only (`POST business-sentinel/scan/`, the **Run Scan** button); there is no scheduler, email, or push. Findings are saved and de-duplicated; **Dismiss** is sticky across re-scans. Needs the `can_view_accounting` permission.
**Where alerts appear:** the Business Sentinel page (table: Severity, Finding, Check, Last detected, Dismiss) and one dashboard "Business Alerts" line: "N unresolved issue(s) found by Business Sentinel — run a scan to review." (a count only, read from the last scan, never triggers one).
**Not built (so not claimed):** automatic/scheduled scans; Sentinel notifications in the bell (no Sentinel notification kind exists); a per-finding detail page (the table row shows the summary only); any CRM checks (CHANGELOG says none by design).
**AI Assistant relation:** none in code. The assistant has no Sentinel tool (tools are reports, receivables, payables, cash, sales, stock, CRM reports). The README lists wiring Sentinel into it as a future follow-up. So the video shows the assistant answering a receivables question and does **not** say it explains alerts.

**Differences from your notes:** the code has five checks as you said, but two of them name a customer: stale receivables (check 4) and credit sales with no invoice/receipt (check 2, its summary shows the customer name). Only check 4 is about customers who owe money.

## Scenes and narration (each scene = max(planned, narration + 1 s))
| # | Scene | Length | Narration | Burned caption(s) |
|---|---|---|---|---|
| 1 | Title | 6.00 s (narr 2.87) | Meet Business Sentinel, in Mega-Net ERP Cloud. | Meet Business Sentinel |
| 2 | Problem | 11.00 s (9.19) | Most owners find money problems too late. A payment nobody chased. Cash that left with no record. Stock that quietly went missing. | Problems are found too late / Unchased payments. Unrecorded cash. Missing stock. |
| 3 | What it watches | 17.00 s (14.70) | Business Sentinel checks five things. Cash or bank movements with no matching record. Credit sales with no invoice or receipt. Unusually large or rare entries in your books. Customers long overdue who have never paid. And stock that dropped with no record. | one short caption per check; the matching row lights up |
| 4 | An alert | 9.15 s (7.75) | Choose Run Scan, and each problem appears as an alert, marked critical, warning or info. Your dashboard shows how many are still open. | Run Scan: alerts by severity / Dashboard shows open alerts |
| 5 | AI Assistant | 8.00 s (5.39) | Want to know more? Ask the AI Assistant in plain words, like who owes us the most money. | Ask: Who owes us the most money? |
| 6 | How to act | 9.00 s (7.56) | To act, read the alert, then chase the customer or fix the record. Once you have looked, dismiss it, and it stays dismissed. | Chase it or fix the record / Dismiss it. It stays dismissed. |
| 7 | Close | 7.59 s (6.19) | Business Sentinel. Spot problems sooner. Learn more at meganet software dot com dot N G. | Spot problems sooner / meganetsoftware.com.ng |

Narration fits every scene with at least 1.0 s to spare (checked by `voice.py`, which prints narration length and scene length per scene before rendering).

## Screens
Real Mega-Net ERP Cloud web UI (`mega-net-erp-cloud-web`, Vite dev server, desktop layout, sidebar expanded, light theme), captured by `capture.mjs` with Playwright. **The backend was not run** (no database or AI key here): every API response is a fictional fixture inside `capture.mjs` ("Sample Customer A Ltd", "Demo Widget", "Demo Trading Co.", round demo amounts). So the screens are the real UI with demo data, and the assistant's answer is a fixture, not a live model reply. Currency symbols are stripped from the page text before capture so none shows. The frames are crops of those screenshots (`screens/`), with a "Demo data" tag on the busier scenes.

## Rebuild
```
cd mega-net-erp-cloud-web && VITE_API_BASE_URL=http://api.demo.test/api/v1/ npx vite --port 5173 --host 127.0.0.1 &
PLAYWRIGHT_PATH=<path to playwright/index.js> node business-sentinel/capture.mjs
python3 -I business-sentinel/voice.py <scratch>/voice
python3 business-sentinel/render.py <scratch>          # add --stills to only draw the busiest frames
```
