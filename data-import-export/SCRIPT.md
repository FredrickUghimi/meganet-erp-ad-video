# Data Import & Export tutorial (Mega-Net ERP Cloud): script, findings, claims

Video: `data_import_export_tutorial_voiced.mp4` (1280x720, 30 fps, libx264 crf 18, AAC; **81.7 s**). Voice `en-NG-AbeoNeural` (edge-tts), no music. Narration 200 words.
No country name or currency symbol is spoken or shown. (The real template file contains a country-specific example row; it is **not** shown. See risks.)
Sources read: `mega-net-erp-cloud` @ 29e00f2, `mega-net-erp-cloud-web` @ 508f801 (CHANGELOG 1.16.0).

## What Import & Export really are (from the code)
- Web only: `src/components/ImportExportBar.tsx`, `src/lib/recordImport/{engine,configs,parsers,types}.ts`, `src/lib/csv.ts`. **The backend has no import or export endpoint** (no CSV/Excel code, no `openpyxl`; `requirements.txt` has none).
- Importable: **Customers, Suppliers, Products & Services** only (`configs.ts`). Transactions are deliberately not importable.
- Format: **CSV only** (`accept=".csv,text/csv"`). No `.xlsx`. UTF-8 BOM tolerated.
- Template: "Download template" gives a CSV with the header and one example row (`templateCsv`).
- Validation before saving (`analyzeCsv`): file empty, missing required column, unknown column, repeated column, no data rows, more than **500 rows**, per-row required fields, email format, date `YYYY-MM-DD`, amounts (2 decimals), yes/no, lead status choices, product/service rules, extra unquoted commas, duplicate product SKU inside the file. **Nothing is sent until the whole file has zero errors.**
- Saving (`runImport`): rows are created **one at a time through the normal "New ..." API call**. A row the server rejects (existing SKU, existing customer with same email/phone/name) is reported by row number and skipped; the rest continue. So after a clean check, a partial result is possible.
- Export: "Export CSV" on the three list pages: **every record** (all pages), file `customers-<date>.csv` etc., UTF-8 with BOM, cells starting with `= + - @` get a leading apostrophe.
- PDF: only Quotation, Invoice, Receipt (Download PDF button), payslips, and the Getting Started guide.
- **Reports and transactions lists have no export** (no CSV, Excel or PDF) in the web app or the API.
- Permission: buttons only show for roles with `can_manage_customers` / `can_manage_suppliers` / `can_manage_inventory`; the create endpoint enforces the same flag (real Staff POST = 403, `evidence/api_evidence.json`).
- Audit trail: each imported row writes the normal `customer.created` / `supplier.created` / `product.created` event. There is **no** "import" or "export" event and exports are not logged (real run: 10 customer + 4 product events, 0 import/export actions).

## Narration, scene by scene (scene length = max(planned, narration + 1 s))
| # | Time | Narration | Caption | Visual | Source |
|---|---|---|---|---|---|
| 0 | 0:00 | Data Import and Export, in Mega-Net ERP Cloud. | Bring your data in. Take your lists out. | Title | none |
| 1 | 0:05 | Your customers, suppliers and products live in Excel. Starting again by hand takes weeks. | Your data lives in Excel / Typing it all again takes weeks | Drawn spreadsheet cards | The problem statement (no product claim) |
| 2 | 0:12 | First, prepare the file. Download the template, fill in your rows, and save the sheet as a C S V file. Customers, suppliers, and products and services can be imported. Sales and other transactions cannot. | Template, then save as CSV / Customers, suppliers, products | Real Customers page (Download template highlighted) + real template column names; sample CSV drawn from `files/customers_fixed.csv`; importable list | `ImportExportBar.tsx` (template button), `csv`-only `accept`, `configs.ts` header comment |
| 3 | 0:27 | Open Import C S V and choose your file. The whole file is checked first, and nothing is saved until every row is valid. Here, four rows have problems, and each one is named by row number. | Checked first. Nothing saved yet. / Four problems, named by row | Real Import panel with the real first-try file: "8 rows, 4 valid, 4 with errors", Rows 3, 4, 5, 7 | panel text in `ImportExportBar.tsx`; `analyzeCsv`; real run |
| 4 | 0:40 | Fix those rows and upload again. Now every row is valid, and the preview shows them. One click imports them, each created just as if you had typed it in. | Fixed file: all rows valid / One click: 8 customers imported | Real preview table (8 rows, no cut text) and real "Imported 8 customers." | `PREVIEW_ROWS`, `runImport` comment, real run |
| 5 | 0:51 | Your customers are in the list, ready to use. Products and services work the same way. | Customers, in the list / Products work the same way | Real Customers list; real Products list (Demo Widget items) | real run; `ProductsListPage.tsx` |
| 6 | 0:59 | To take data out, press Export C S V. You get every record, not just the page you see, in a file Excel opens. Invoices, quotations and receipts download as P D F. Reports are viewed on screen today. | Export CSV: every record / PDF for invoices, quotations, receipts | The real downloaded export file shown as text; card: CSV, PDF, Reports "no file export today" | `loadAll` ("Every record to export"), BOM in `downloadCsv`, `InvoiceDetailPage/QuotationDetailPage/ReceiptDetailPage` `downloadPdf`; absence of any report export (grep of `pages/*Report*`, `components/reports`) |
| 7 | 1:14 | Only roles that manage that kind of record see these buttons. Learn more at meganet software dot com dot N G. | Only the right roles see them / meganetsoftware.com.ng | Role-flag card; close | `ImportExportBar.tsx` permission check; `core/permissions.py`; real Staff 403 |

Chapters: 0:00 Intro, 0:05 The problem, 0:12 Prepare the file, 0:27 The checks, 0:40 Fix and import, 0:51 See the data, 0:59 Take it back out, 1:14 Who can do it.

## Screens: what is real
- `screens/*.png`: the **real web front end** (Vite dev server of `mega-net-erp-cloud-web`) talking to the **real backend** (Django + PostgreSQL, throwaway database seeded by `seed_demo.py`). Captured at a desktop layout (1500 px wide, 2x, sidebar expanded). `capture.mjs` really uploads the sample files through the Import panel; every message shown is the app's own. Currency symbols are stripped, version footer removed. Some video frames crop to the page area for legibility.
- Drawn by `render.py` (not screenshots): title, spreadsheet cards, the sample-file grid (from the real CSV), the exported-file view (the real downloaded text), the CSV/PDF/Reports card and the role card.
- Nothing is API-only except Audit evidence (`evidence/api_evidence.json`) which is in this document and not in the video. Every import/export in the video has a web screen.
- Frames are labelled "Demo data" on busy scenes.

## Build
`SP=<scratch with venv> bash run_demo.sh` (resets the database, seeds, captures), then `python3 -I voice.py <scratch>/voice` and `python3 render.py <scratch>`.
