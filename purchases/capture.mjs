// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) talking to the REAL backend
// (Django + PostgreSQL, throwaway database 'pur_demo', seeded by seed_demo.py). Desktop layout, sidebar expanded.
// Flow, by clicking the real buttons: suppliers list -> New Supplier -> New Purchase (two lines, paid later) -> purchases list ->
// products list + inventory report (stock and average cost up) -> dashboard (Money You Owe up) -> New Payment "Payment to a supplier"
// -> dashboard (owed and cash down) -> Purchase Return (credit note) -> supplier page and statement.
// Currency symbols / country names are stripped from the page text, the version footer is removed.
// env: PLAYWRIGHT_PATH (node_modules path), TOKEN_FILE (outside the repo; owner, purchasing-staff, sales-staff tokens)
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
const APP = 'http://127.0.0.1:5173', API = 'http://127.0.0.1:8000/api/v1'
const HERE = new URL('./', import.meta.url).pathname, OUT = HERE + 'screens/', EVD = HERE + 'evidence/'
const [ownerTok, buyerTok, salesTok] = fs.readFileSync(process.env.TOKEN_FILE, 'utf8').trim().split('\n')
const BAD = /[₦$€£¥₹]|Nigeria|Lagos|Abuja|NGN|\+234|naira/i
const browser = await chromium.launch()
const mk = async (tok) => {
  const ctx = await browser.newContext({ viewport: { width: 1180, height: 1000 }, deviceScaleFactor: 2, colorScheme: 'light' })
  await ctx.addInitScript(t => localStorage.setItem('mega-net-erp:token', t), tok)
  await ctx.addInitScript(() => {
    const scrub = () => { const w = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT); let n
      while ((n = w.nextNode())) if (!['SCRIPT', 'STYLE'].includes(n.parentNode.nodeName) && /[₦$€£]/.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(/[₦$€£]/g, '') }
    new MutationObserver(scrub).observe(document, { childList: true, subtree: true, characterData: true }); setInterval(scrub, 50) })
  const pg = await ctx.newPage(); pg.on('pageerror', e => console.log('PAGE ERROR', e.message))
  await pg.route(/\/src\/lib\/currencies\.ts/, async r => { const res = await r.fetch(); let t = await res.text(); t = t.replace(/symbol: '[^']*'/g, "symbol: ''"); await r.fulfill({ response: res, body: t }) })
  return pg
}
const j = async (path, tok) => { const r = await fetch(API + path, { headers: { Authorization: 'Token ' + tok } }); if ([401, 403, 429].includes(r.status)) throw new Error(`HTTP ${r.status} on ${path}: ${await r.text()}`); return r.json().catch(() => null) }
const owner = await mk(ownerTok), buyer = await mk(buyerTok), sales = await mk(salesTok)
const clean = (p) => p.evaluate(() => { document.querySelectorAll('*').forEach(e => { if (e.children.length === 0 && /Backend (unavailable|\d)|Frontend \d/i.test(e.textContent || '')) e.remove() })
  document.querySelectorAll('nav, aside, .sidebar').forEach(e => { e.scrollTop = 0 }) })
const shot = async (n, p) => { await clean(p); await p.waitForTimeout(500)
  const t = await p.locator('body').innerText(); if (BAD.test(t)) throw new Error('forbidden text on ' + n + ': ' + t.match(BAD)[0])
  await p.screenshot({ path: OUT + n + '.png', fullPage: false }); console.log('shot', n) }
const boxes = {}
const bx = async (p, k, sel, nth = 0) => { const b = await p.locator(sel).nth(nth).boundingBox(); if (!b) throw new Error('no box for ' + k); boxes[k] = { x: b.x * 2, y: b.y * 2, w: b.width * 2, h: b.height * 2 } }
const rowOf = (name) => `.ag-row:has-text("${name}")`
const log = {}
const grid = async (p) => { await p.waitForSelector('.ag-row'); await p.waitForTimeout(900) }
const widenCol = async (p, header, dx) => { const h = p.locator('.ag-header-cell', { hasText: header }).first(); const r = h.locator('.ag-header-cell-resize'); const b = await r.boundingBox()
  await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2); await p.mouse.down(); await p.mouse.move(b.x + dx, b.y + b.height / 2, { steps: 8 }); await p.mouse.up(); await p.waitForTimeout(500) }
const rows = async (p) => (await p.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
const cards = async (p) => (await p.locator('.summary-card').allInnerTexts()).map(t => t.replace(/\n+/g, ': '))

// 1. suppliers: the list, then New Supplier
await owner.goto(APP + '/suppliers'); await grid(owner)
log.suppliers_before = await rows(owner)
await owner.getByRole('button', { name: 'New Supplier' }).click(); await owner.waitForSelector('#supplier-name')
await owner.fill('#supplier-name', 'Sample Supplier A Ltd'); await owner.fill('#supplier-phone', '555 0111'); await owner.fill('#supplier-email', 'supplier.a@demo.example'); await owner.waitForTimeout(400)
log.supplier_form_fields = (await owner.locator('form.card label').allInnerTexts())
await bx(owner, 'supplier_form', 'form.card'); await bx(owner, 'suppliers_grid_f', '[aria-label="Suppliers"]'); await shot('supplier_form', owner)
await owner.getByRole('button', { name: 'Save Supplier' }).click(); await owner.waitForSelector(rowOf('Sample Supplier A Ltd')); await owner.waitForTimeout(900)
log.suppliers_after = await rows(owner); await bx(owner, 'suppliers_grid', '[aria-label="Suppliers"]'); await bx(owner, 'supplier_a_row', rowOf('Sample Supplier A Ltd')); await shot('suppliers_after', owner)

// 2. before: inventory report (average cost) and dashboard
await owner.goto(APP + '/reports/inventory'); await owner.waitForSelector('text=Stock Value'); await grid(owner); await owner.waitForTimeout(600)
log.report_before = await rows(owner); await bx(owner, 'report_grid_b', '[aria-label="Inventory report"], .ag-root-wrapper'); await shot('report_before', owner)
await owner.goto(APP + '/'); await owner.waitForSelector('text=Money You Owe'); await owner.waitForTimeout(1500)
log.dashboard_before = await cards(owner); await bx(owner, 'dash_owe_b', '.summary-card:has-text("Money You Owe")'); await bx(owner, 'dash_cash_b', '.summary-card:has-text("Cash & Bank")'); await bx(owner, 'dash_cards_b', '.dashboard-grid'); await shot('dashboard_before', owner)

// 3. purchase, paid later: two lines
await owner.goto(APP + '/purchases/new'); await owner.waitForSelector('#purchase-supplier'); await owner.waitForFunction(() => document.querySelectorAll('#purchase-supplier option').length > 3)
await owner.selectOption('#purchase-supplier', { label: 'Sample Supplier A Ltd' })
await owner.locator('[aria-label="Product"]').first().selectOption({ label: 'Demo Widget Small (DW-S)' }); await owner.locator('[aria-label="Quantity"]').first().fill('50'); await owner.locator('[aria-label="Unit price"]').first().fill('14')
await owner.getByRole('button', { name: 'Add Line' }).click()
await owner.locator('[aria-label="Product"]').nth(1).selectOption({ label: 'Demo Widget Medium (DW-M)' }); await owner.locator('[aria-label="Quantity"]').nth(1).fill('20'); await owner.locator('[aria-label="Unit price"]').nth(1).fill('22'); await owner.waitForTimeout(500)
log.purchase_form_fields = (await owner.locator('form.card label').allInnerTexts()); log.purchase_total_shown = (await owner.locator('.summary-card-value').first().innerText())
await bx(owner, 'purchase_form', 'form.card'); await bx(owner, 'purchase_supplier', '#purchase-supplier'); await bx(owner, 'purchase_lines', '.line-items'); await bx(owner, 'purchase_paid', '#purchase-amount-paid'); await bx(owner, 'purchase_total', '.summary-card-value'); await shot('purchase_form', owner)
await owner.getByRole('button', { name: 'Record Purchase' }).click(); await owner.waitForURL(/\/purchases$/, { timeout: 15000 }); await grid(owner)
await owner.setViewportSize({ width: 1260, height: 1000 }); await owner.waitForTimeout(600); await widenCol(owner, 'Supplier', 34); await owner.evaluate(() => window.getSelection().removeAllRanges()); await owner.mouse.click(1000, 40); log.purchases_list = await rows(owner); await bx(owner, 'purchases_grid', '[aria-label="Purchases"]'); await bx(owner, 'purchase_new_row', rowOf('Sample Supplier A Ltd')); await shot('purchases_list', owner); await owner.setViewportSize({ width: 1180, height: 1000 })
const purchases = await j('/purchases/', ownerTok); log.new_purchase_id = purchases.results.find(p => p.supplier_name === 'Sample Supplier A Ltd').id

// 4. stock and average cost up, money you owe up
await owner.goto(APP + '/products'); await grid(owner); log.products_after = await rows(owner); await bx(owner, 'products_grid', '[aria-label="Products"]'); await bx(owner, 'small_row', rowOf('Demo Widget Small')); await bx(owner, 'medium_row', rowOf('Demo Widget Medium')); await shot('products_after_purchase', owner)
await owner.goto(APP + '/reports/inventory'); await owner.waitForSelector('text=Stock Value'); await grid(owner); await owner.waitForTimeout(600)
log.report_after = await rows(owner); await shot('report_after', owner)
await owner.goto(APP + '/'); await owner.waitForSelector('text=Money You Owe'); await owner.waitForTimeout(1500)
log.dashboard_after_purchase = await cards(owner); await bx(owner, 'dash_owe_1', '.summary-card:has-text("Money You Owe")'); await bx(owner, 'dash_cash_1', '.summary-card:has-text("Cash & Bank")'); await bx(owner, 'dash_cards_1', '.dashboard-grid'); await shot('dashboard_after_purchase', owner)
await owner.goto(APP + '/suppliers'); await grid(owner); log.suppliers_owing = await rows(owner); await bx(owner, 'suppliers_grid_2', '[aria-label="Suppliers"]'); await bx(owner, 'supplier_a_row_2', rowOf('Sample Supplier A Ltd')); await shot('suppliers_owing', owner)

// 5. payment to the supplier
await owner.goto(APP + '/payments'); await owner.getByRole('button', { name: 'New Payment' }).click(); await owner.waitForSelector('#payment-direction'); await owner.waitForFunction(() => document.querySelectorAll('#payment-direction option').length > 1)
await owner.selectOption('#payment-direction', 'to_supplier'); await owner.waitForSelector('#payment-supplier'); await owner.waitForFunction(() => document.querySelectorAll('#payment-supplier option').length > 3)
await owner.selectOption('#payment-supplier', { label: 'Sample Supplier A Ltd' }); await owner.fill('#payment-amount', '500'); await owner.selectOption('#payment-method', 'Bank Transfer'); await owner.waitForTimeout(500)
log.payment_form_fields = (await owner.locator('form.card label').allInnerTexts()); log.payment_direction_options = await owner.locator('#payment-direction option').allInnerTexts()
log.payment_has_purchase_picker = await owner.locator('form.card select, form.card input').evaluateAll(els => els.map(e => e.id || e.getAttribute('aria-label')))
await bx(owner, 'payment_form', 'form.card'); await bx(owner, 'payment_direction', '#payment-direction'); await bx(owner, 'payment_amount', '#payment-amount'); await bx(owner, 'payment_paidfrom', '#payment-bank-account'); await shot('payment_form', owner)
await owner.getByRole('button', { name: 'Record Payment' }).click(); await owner.waitForSelector(rowOf('Sample Supplier A Ltd')); await owner.waitForTimeout(1200)
log.payments_list = await rows(owner); await bx(owner, 'payments_grid', '[aria-label="Payments"]'); await bx(owner, 'payment_row', rowOf('Sample Supplier A Ltd')); await shot('payments_list', owner)

// 6. owed and cash go down
await owner.goto(APP + '/'); await owner.waitForSelector('text=Money You Owe'); await owner.waitForTimeout(1500)
log.dashboard_after_payment = await cards(owner); await bx(owner, 'dash_owe_2', '.summary-card:has-text("Money You Owe")'); await bx(owner, 'dash_cash_2', '.summary-card:has-text("Cash & Bank")'); await bx(owner, 'dash_cards_2', '.dashboard-grid'); await shot('dashboard_after_payment', owner)
await owner.goto(APP + '/reports/payables'); await grid(owner); log.payables = await rows(owner); await bx(owner, 'payables_grid', '[aria-label="Payables"]'); await shot('payables', owner)
await owner.goto(APP + '/purchases'); await grid(owner); log.purchases_list_after_payment = await rows(owner)

// 7. a wrong purchase: no edit or delete in the web app; a purchase return
await owner.goto(APP + '/purchase-returns/new'); await owner.waitForSelector('#return-purchase-id'); await owner.fill('#return-purchase-id', String(log.new_purchase_id))
await bx(owner, 'return_load', 'form.card'); await owner.getByRole('button', { name: 'Load Purchase' }).click(); await owner.waitForSelector('#purchase-return-date'); await owner.waitForTimeout(500)
await owner.locator('[aria-label="Quantity to return for Demo Widget Medium"]').fill('5'); await owner.fill('#purchase-return-reason', 'Damaged on arrival'); await owner.waitForTimeout(500)
log.return_form_labels = (await owner.locator('form.card label').allInnerTexts()); log.return_refund_options = await owner.locator('#purchase-return-refund-method option').allInnerTexts()
await bx(owner, 'return_form', 'form.card >> nth=1'); await bx(owner, 'return_qty', '[aria-label="Quantity to return for Demo Widget Medium"]'); await bx(owner, 'return_meta', '.list-item-meta'); await shot('return_form', owner)
await owner.getByRole('button', { name: 'Save Return' }).click(); await owner.waitForURL(/\/purchase-returns$/, { timeout: 15000 }); await grid(owner)
log.returns_list = await rows(owner); await bx(owner, 'returns_grid', '[aria-label="Purchase Returns"]'); await shot('returns_list', owner)
await owner.goto(APP + '/products'); await grid(owner); log.products_after_return = await rows(owner); await bx(owner, 'products_grid_r', '[aria-label="Products"]'); await bx(owner, 'medium_row_r', rowOf('Demo Widget Medium')); await shot('products_after_return', owner)
await owner.goto(APP + '/reports/inventory'); await owner.waitForSelector('text=Stock Value'); await grid(owner); await owner.waitForTimeout(600); log.report_after_return = await rows(owner); await shot('report_after_return', owner)
await owner.goto(APP + '/'); await owner.waitForSelector('text=Money You Owe'); await owner.waitForTimeout(1500)
log.dashboard_after_return = await cards(owner); await bx(owner, 'dash_owe_3', '.summary-card:has-text("Money You Owe")'); await bx(owner, 'dash_cash_3', '.summary-card:has-text("Cash & Bank")'); await bx(owner, 'dash_cards_3', '.dashboard-grid'); await shot('dashboard_after_return', owner)

// 8. supplier page and statement
await owner.goto(APP + '/suppliers'); await grid(owner); await owner.getByRole('link', { name: 'Sample Supplier A Ltd' }).click(); await owner.waitForSelector('text=Balance Owed'); await owner.waitForTimeout(1200)
log.supplier_page = (await owner.locator('main, .page').first().innerText()).replace(/\n+/g, ' | '); await bx(owner, 'supplier_balance_card', '.summary-card'); await shot('supplier_page', owner)
await owner.getByRole('link', { name: 'Statement' }).click(); await owner.waitForSelector('text=Statement'); await owner.waitForTimeout(1500)
log.statement = (await owner.locator('main, .page').first().innerText()).replace(/\n+/g, ' | '); await shot('supplier_statement', owner)

// evidence only (not in the video): who sees what
log.buyer_sidebar = (await buyer.goto(APP + '/')) && (await buyer.waitForTimeout(2500), (await buyer.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean))
log.sales_staff_sidebar = (await sales.goto(APP + '/')) && (await sales.waitForTimeout(2500), (await sales.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean))
log.audit = (await j('/audit-logs/?page_size=100', ownerTok)).results.map(e => `${e.action} by ${e.actor_email}`).reverse()
log.movements = (await j('/stock-movements/?page_size=100', ownerTok)).results.map(m => `${m.product_name} ${m.movement_type} ${m.quantity_delta} ${m.reference}`)
log.final_balances = { suppliers: (await j('/suppliers/', ownerTok)).results.map(s => `${s.name}: ${s.balance}`), cash: (await j('/bank-accounts/', ownerTok)).results.map(a => `${a.name}: ${a.current_balance}`) }
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); fs.writeFileSync(EVD + 'capture_log.json', JSON.stringify(log, null, 1)); await browser.close(); console.log(JSON.stringify(log, null, 1))
