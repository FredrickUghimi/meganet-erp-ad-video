// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) talking to the REAL backend
// (Django + PostgreSQL, throwaway database 'import_demo', seeded by seed_demo.py). Desktop layout, sidebar expanded.
// It really uploads the sample CSV files through the Import panel, so every message on screen is the app's own.
// Currency symbols / country names are stripped from the page text, the version footer is removed.
// env: PLAYWRIGHT_PATH (node_modules path), TOKEN_FILE (outside the repo; first line owner token, second staff token)
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
const APP = 'http://127.0.0.1:5173', API = 'http://127.0.0.1:8000/api/v1'
const HERE = new URL('./', import.meta.url).pathname, OUT = HERE + 'screens/', FILES = HERE + 'files/', EVD = HERE + 'evidence/'
const [ownerTok, staffTok] = fs.readFileSync(process.env.TOKEN_FILE, 'utf8').trim().split('\n')
const BAD = /[₦$€£]|Nigeria|Lagos|Abuja|NGN|\+234|naira/i
const browser = await chromium.launch()
const mk = async (tok) => {
  const ctx = await browser.newContext({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: 2, colorScheme: 'light', acceptDownloads: true })
  await ctx.addInitScript(t => localStorage.setItem('mega-net-erp:token', t), tok)
  await ctx.addInitScript(() => {
    const scrub = () => { const w = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT); let n
      while ((n = w.nextNode())) if (!['SCRIPT', 'STYLE'].includes(n.parentNode.nodeName) && /[₦$€£]/.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(/[₦$€£]/g, '') }
    new MutationObserver(scrub).observe(document, { childList: true, subtree: true, characterData: true }); setInterval(scrub, 50) })
  const pg = await ctx.newPage(); pg.on('pageerror', e => console.log('PAGE ERROR', e.message))
  await pg.route(/\/src\/lib\/currencies\.ts/, async r => { const res = await r.fetch(); let t = await res.text(); t = t.replace(/symbol: '[^']*'/g, "symbol: ''"); await r.fulfill({ response: res, body: t }) })
  return pg
}
const pg = await mk(ownerTok)
const clean = () => pg.evaluate(() => { document.querySelectorAll('*').forEach(e => { if (e.children.length === 0 && /Backend (unavailable|\d)|Frontend \d/i.test(e.textContent || '')) e.remove() })
  document.querySelectorAll('nav, aside, .sidebar').forEach(e => { e.scrollTop = 0 }) })
const shot = async (n, locator) => { await clean(); await pg.waitForTimeout(400)
  const t = await pg.locator('body').innerText(); if (BAD.test(t)) throw new Error('forbidden text on ' + n + ': ' + t.match(BAD)[0])
  await pg.screenshot({ path: OUT + n + '.png', fullPage: false }); console.log('shot', n) }
const dl = async (clickFn, name) => { const [d] = await Promise.all([pg.waitForEvent('download'), clickFn()]); await d.saveAs(name); console.log('downloaded', d.suggestedFilename()); return d.suggestedFilename() }
const widen = async (h) => { const hd = pg.locator('.ag-header-cell', { hasText: h }).first().locator('.ag-header-cell-resize'); const b = await hd.boundingBox()
  if (b) { await pg.mouse.move(b.x + b.width / 2, b.y + b.height / 2); await pg.mouse.down(); await pg.mouse.move(b.x + 120, b.y + b.height / 2, { steps: 8 }); await pg.mouse.up() } await pg.waitForTimeout(300) }
const names = {}, boxes = {}
const bx = async (k, sel) => { const b = await pg.locator(sel).first().boundingBox(); boxes[k] = b && { x: b.x * 2, y: b.y * 2, w: b.width * 2, h: b.height * 2 } }

// 1. empty customers page: the three buttons
await pg.goto(APP + '/customers'); await pg.waitForSelector('text=No customers yet'); await bx('download_template', 'button:has-text("Download template")'); await bx('export_btn', 'button:has-text("Export CSV")'); await bx('import_btn_top', 'button:has-text("Import CSV")'); await shot('customers_empty')
// 2. real template download
names.template = await dl(() => pg.getByRole('button', { name: 'Download template' }).click(), EVD + 'customers-template-downloaded.csv')
// 3. import file with mistakes
await pg.getByRole('button', { name: 'Import CSV' }).click(); await pg.waitForSelector('#import-file')
await pg.setInputFiles('#import-file', FILES + 'customers_first_try.csv'); await pg.waitForSelector('text=nothing has been imported')
await pg.locator('#import-file').scrollIntoViewIfNeeded(); await bx('errors_summary', 'section[aria-label^="Import"] >> text=8 rows, 4 valid'); await bx('errors_list', '[role=alert]'); await bx('panel_intro', '.form-hint'); await shot('import_errors')
// 4. fixed file: preview
await pg.setInputFiles('#import-file', FILES + 'customers_fixed.csv'); await pg.waitForSelector('table[aria-label="Import preview"]')
await bx('preview_table', 'table[aria-label="Import preview"]'); await bx('import_button', 'button:has-text("Import 8 customers")'); await shot('import_preview')
// 5. import it
await pg.getByRole('button', { name: /^Import 8 customers$/ }).click(); await pg.waitForSelector('text=Imported 8 customers.')
await bx('imported_msg', '[role=status]'); await shot('import_done')
// 6. the list
await pg.goto(APP + '/customers'); await pg.waitForSelector('text=Sample Customer H Ltd'); await pg.waitForTimeout(800); await widen('Email'); await shot('customers_list')
// 7. export (all records), as the real downloaded file
names.export = await dl(() => pg.getByRole('button', { name: 'Export CSV' }).click(), EVD + 'customers-export-downloaded.csv')
// 8. products: import and list
await pg.goto(APP + '/products'); await pg.waitForSelector('button:has-text("Import CSV")'); await shot('products_empty')
await pg.getByRole('button', { name: 'Import CSV' }).click(); await pg.setInputFiles('#import-file', FILES + 'products.csv'); await pg.waitForSelector('table[aria-label="Import preview"]')
await shot('products_preview')
await pg.getByRole('button', { name: /^Import 4 items$/ }).click(); await pg.waitForSelector('text=Imported 4 items.'); await shot('products_done')
await pg.goto(APP + '/products'); await pg.waitForSelector('text=Demo Widget Small'); await pg.waitForTimeout(800); await shot('products_list')
names.productExport = await dl(() => pg.getByRole('button', { name: 'Export CSV' }).click(), EVD + 'products-export-downloaded.csv')
// 9. evidence only (not in the video): a customer that already exists; a cell that starts with "="
await pg.goto(APP + '/customers'); await pg.waitForSelector('text=Sample Customer H Ltd')
await pg.getByRole('button', { name: 'Import CSV' }).click(); await pg.setInputFiles('#import-file', FILES + 'customers_duplicate_check.csv'); await pg.waitForSelector('table[aria-label="Import preview"]')
await pg.getByRole('button', { name: /^Import 2 customers$/ }).click(); await pg.waitForSelector('text=could not be saved'); await pg.waitForTimeout(500)
fs.writeFileSync(EVD + 'duplicate-result.txt', await pg.locator('[role=status]').innerText()); await pg.screenshot({ path: EVD + 'duplicate-result.png' })
await pg.setInputFiles('#import-file', FILES + 'customers_formula_check.csv'); await pg.waitForSelector('table[aria-label="Import preview"]')
await pg.getByRole('button', { name: /^Import 1 customer$/ }).click(); await pg.waitForSelector('text=Imported 1 customer.')
await pg.goto(APP + '/customers'); await pg.waitForSelector('text=1+1 Test Ltd'); 
names.formulaExport = await dl(() => pg.getByRole('button', { name: 'Export CSV' }).click(), EVD + 'customers-export-with-formula-cell.csv')
// 10. a Staff user: no buttons (evidence)
const sp = await mk(staffTok); await sp.goto(APP + '/customers'); await sp.waitForTimeout(2500)
fs.writeFileSync(EVD + 'staff-customers-page.txt', (await sp.locator('main, body').first().innerText()).split('\n').filter(l => /customer|import|export|template|permission|access/i.test(l)).join('\n'))
await sp.screenshot({ path: EVD + 'staff-customers-page.png' })
// 11. API evidence: audit trail after the imports; what Staff gets from the create endpoint
const j = async (path, tok, opt = {}) => { const r = await fetch(API + path, { ...opt, headers: { Authorization: 'Token ' + tok, 'Content-Type': 'application/json' } }); return { status: r.status, body: await r.json().catch(() => null) } }
const audit = await j('/audit-logs/?page_size=200', ownerTok)
const counts = {}; for (const e of audit.body.results) counts[e.action] = (counts[e.action] || 0) + 1
const sample = audit.body.results.find(e => e.action === 'customer.created')
fs.writeFileSync(EVD + 'api_evidence.json', JSON.stringify({ audit_status: audit.status, audit_total: audit.body.count, action_counts: counts, import_actions: Object.keys(counts).filter(a => /import|export/i.test(a)), sample_customer_created: sample,
  staff_create_customer: await j('/customers/', staffTok, { method: 'POST', body: JSON.stringify({ name: 'Sample Customer X Ltd' }) }), downloads: names }, null, 1))
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); await browser.close(); console.log('done', names)
