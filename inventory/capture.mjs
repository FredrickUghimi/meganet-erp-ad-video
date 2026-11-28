// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) talking to the REAL backend
// (Django + PostgreSQL, throwaway database 'inv_demo', seeded by seed_demo.py). Desktop layout, sidebar expanded.
// Flow, by clicking the real buttons: product list -> New Product with a reorder level -> purchase (stock goes up) ->
// a sale as a cashier (stock goes down; a sale larger than the stock is refused) -> list, dashboard, notification bell, inventory report.
// Currency symbols / country names are stripped from the page text, the version footer is removed.
// env: PLAYWRIGHT_PATH (node_modules path), TOKEN_FILE (outside the repo; owner, sales-staff, inventory-manager tokens)
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
const APP = 'http://127.0.0.1:5173', API = 'http://127.0.0.1:8000/api/v1'
const HERE = new URL('./', import.meta.url).pathname, OUT = HERE + 'screens/', EVD = HERE + 'evidence/'
const [ownerTok, salesTok, stockTok] = fs.readFileSync(process.env.TOKEN_FILE, 'utf8').trim().split('\n')
const BAD = /[₦$€£¥₹]|Nigeria|Lagos|Abuja|NGN|\+234|naira/i
const browser = await chromium.launch()
const mk = async (tok) => {
  const ctx = await browser.newContext({ viewport: { width: 1500, height: 1120 }, deviceScaleFactor: 2, colorScheme: 'light' })
  await ctx.addInitScript(t => localStorage.setItem('mega-net-erp:token', t), tok)
  await ctx.addInitScript(() => {
    const scrub = () => { const w = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT); let n
      while ((n = w.nextNode())) if (!['SCRIPT', 'STYLE'].includes(n.parentNode.nodeName) && /[₦$€£]/.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(/[₦$€£]/g, '') }
    new MutationObserver(scrub).observe(document, { childList: true, subtree: true, characterData: true }); setInterval(scrub, 50) })
  const pg = await ctx.newPage(); pg.on('pageerror', e => console.log('PAGE ERROR', e.message))
  await pg.route(/\/src\/lib\/currencies\.ts/, async r => { const res = await r.fetch(); let t = await res.text(); t = t.replace(/symbol: '[^']*'/g, "symbol: ''"); await r.fulfill({ response: res, body: t }) })
  return pg
}
const j = async (path, tok, opt = {}) => { const r = await fetch(API + path, { ...opt, headers: { Authorization: 'Token ' + tok, 'Content-Type': 'application/json' } }); if ([401, 403, 429].includes(r.status) && !opt.expect) throw new Error(`HTTP ${r.status} on ${path}: ${await r.text()}`); return { status: r.status, body: await r.json().catch(() => null) } }
const owner = await mk(ownerTok), cashier = await mk(salesTok), stockMgr = await mk(stockTok)
const clean = (p) => p.evaluate(() => { document.querySelectorAll('*').forEach(e => { if (e.children.length === 0 && /Backend (unavailable|\d)|Frontend \d/i.test(e.textContent || '')) e.remove() })
  document.querySelectorAll('nav, aside, .sidebar').forEach(e => { e.scrollTop = 0 }) })
const shot = async (n, p, dir = OUT) => { await clean(p); await p.waitForTimeout(500)
  const t = await p.locator('body').innerText(); if (BAD.test(t)) throw new Error('forbidden text on ' + n + ': ' + t.match(BAD)[0])
  await p.screenshot({ path: dir + n + '.png', fullPage: false }); console.log('shot', n) }
const boxes = {}
const bx = async (p, k, sel, nth = 0) => { const b = await p.locator(sel).nth(nth).boundingBox(); if (!b) throw new Error('no box for ' + k); boxes[k] = { x: b.x * 2, y: b.y * 2, w: b.width * 2, h: b.height * 2 } }
const rowOf = (name) => `.ag-row:has-text("${name}")`
const log = {}
const grid = async (p) => { await p.waitForSelector('.ag-row'); await p.waitForTimeout(900) }
const stockOf = async (p, name) => (await p.locator(rowOf(name)).first().innerText()).replace(/\s+/g, ' ')
const widenGrid = (p) => p.addStyleTag({ content: '.ag-cell{overflow:visible !important}' })

// 1. product list before: stock levels and the Low Stock badge (Demo Widget Extra starts below its reorder level)
await owner.goto(APP + '/products'); await grid(owner)
log.list_before = { rows: (await owner.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' ')), sidebar: (await owner.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean) }
await bx(owner, 'list_grid', '[aria-label="Products"]'); await bx(owner, 'extra_row', rowOf('Demo Widget Extra')); await shot('products_before', owner)

// 2. New Product, with a reorder level
await owner.getByRole('button', { name: 'New Product' }).click(); await owner.waitForSelector('#product-name')
await owner.fill('#product-name', 'Demo Widget Mini'); await owner.fill('#product-sku', 'DW-N'); await owner.fill('#product-category', 'Widgets'); await owner.fill('#product-price', '15'); await owner.fill('#product-reorder-level', '10'); await owner.waitForTimeout(400)
log.form_sku = await owner.inputValue('#product-sku'); log.form_hint = (await owner.locator('.form-hint').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
await bx(owner, 'form', 'form.card'); await bx(owner, 'reorder_field', '#product-reorder-level'); await bx(owner, 'hint_open', '.form-hint >> nth=1'); await shot('product_form', owner)
await owner.getByRole('button', { name: 'Save Product' }).click(); await owner.waitForSelector(rowOf('Demo Widget Mini')); await owner.waitForTimeout(900)
log.mini_after_create = await stockOf(owner, 'Demo Widget Mini'); await bx(owner, 'mini_row', rowOf('Demo Widget Mini')); await bx(owner, 'list_grid2', '[aria-label="Products"]'); await shot('product_created', owner)

// 3. purchase: stock goes up
await owner.goto(APP + '/purchases/new'); await owner.waitForSelector('#purchase-supplier'); await owner.waitForFunction(() => document.querySelectorAll('#purchase-supplier option').length > 1)
await owner.selectOption('#purchase-supplier', { label: 'Sample Supplier A Ltd' })
await owner.locator('[aria-label="Product"]').first().selectOption({ label: 'Demo Widget Mini (' + log.form_sku + ')' }); await owner.locator('[aria-label="Quantity"]').first().fill('40'); await owner.locator('[aria-label="Unit price"]').first().fill('7'); await owner.waitForTimeout(400)
await bx(owner, 'purchase_form', 'form.card'); await shot('purchase_form', owner)
await owner.getByRole('button', { name: 'Record Purchase' }).click(); await owner.waitForURL(/\/purchases$/, { timeout: 15000 }).catch(() => {}); await owner.waitForTimeout(900)
log.after_purchase_url = owner.url()
await owner.goto(APP + '/products'); await grid(owner); log.mini_after_purchase = await stockOf(owner, 'Demo Widget Mini'); await bx(owner, 'mini_row2', rowOf('Demo Widget Mini')); await bx(owner, 'list_grid3', '[aria-label="Products"]'); await shot('products_after_purchase', owner)

// 4. sale by a cashier: first too many (refused), then a normal sale (stock goes down)
await cashier.goto(APP + '/sales/new'); await cashier.waitForSelector('#sale-customer'); await cashier.waitForFunction(() => document.querySelectorAll('#sale-customer option').length > 1)
await cashier.selectOption('#sale-customer', { label: 'Sample Customer A Ltd' })
await cashier.locator('[aria-label="Product"]').first().selectOption({ label: 'Demo Widget Extra (DW-X)' }); await cashier.locator('[aria-label="Quantity"]').first().fill('50'); await cashier.waitForTimeout(300)
await cashier.getByRole('button', { name: 'Record Sale' }).click(); await cashier.waitForSelector('.form-error'); await cashier.waitForTimeout(500)
log.refused_message = await cashier.locator('.form-error').first().innerText(); await bx(cashier, 'refused_error', '.form-error'); await bx(cashier, 'sale_form_refused', 'form.card'); await shot('sale_refused', cashier)
await cashier.locator('[aria-label="Product"]').first().selectOption({ label: 'Demo Widget Large (DW-L)' }); await cashier.locator('[aria-label="Quantity"]').first().fill('2'); await cashier.waitForTimeout(400)
await bx(cashier, 'sale_form', 'form.card'); await shot('sale_form', cashier)
await cashier.getByRole('button', { name: 'Record Sale' }).click(); await cashier.waitForURL(/\/sales$/, { timeout: 15000 }); await cashier.waitForTimeout(900)
log.sale_recorded_url = cashier.url(); log.cashier_sidebar = (await cashier.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean)
await owner.goto(APP + '/products'); await grid(owner); log.large_after_sale = await stockOf(owner, 'Demo Widget Large'); log.list_after_sale = (await owner.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
await bx(owner, 'large_row', rowOf('Demo Widget Large')); await bx(owner, 'list_grid4', '[aria-label="Products"]'); await shot('products_after_sale', owner)

// 5. where the warning shows: dashboard, notification bell, inventory report
await owner.setViewportSize({ width: 1500, height: 1500 }); await owner.goto(APP + '/'); await owner.waitForSelector('text=Low Stock Alerts'); await owner.waitForTimeout(1200)
await bx(owner, 'dash_alerts', 'section.card:has(h2:text-is("Business Alerts"))'); await bx(owner, 'dash_low', 'section.card:has(h2:text-is("Low Stock Alerts"))'); log.dashboard_low = (await owner.locator('section.card:has(h2:text-is("Low Stock Alerts"))').innerText()).replace(/\n+/g, ' | ')
const ba = owner.locator('section.card:has(h2:has-text("Alerts")):not(:has(h2:text-is("Low Stock Alerts")))').first(); if (await ba.count()) { log.business_alerts = (await ba.innerText()).replace(/\n+/g, ' | ') }
await shot('dashboard', owner)
await owner.locator('.notification-bell button').first().click(); await owner.waitForSelector('.notification-panel'); await owner.waitForTimeout(800)
log.bell = (await owner.locator('.notification-panel').innerText()).replace(/\n+/g, ' | '); await bx(owner, 'bell_panel', '.notification-panel'); await bx(owner, 'bell_button', '.notification-bell button'); await shot('bell', owner)
await owner.keyboard.press('Escape')
await owner.goto(APP + '/reports/inventory'); await owner.waitForSelector('text=Stock Value'); await grid(owner); await owner.waitForTimeout(600)
log.report_cards = (await owner.locator('.summary-card').allInnerTexts()).map(t => t.replace(/\n/g, ': ')); log.report_rows = (await owner.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
await bx(owner, 'report_cards', '.dashboard-grid'); await bx(owner, 'report_low', 'section.card:has(h2:text-is("Low Stock"))'); await shot('inventory_report', owner)

// evidence only (not in the video): what other roles see
log.cashier_dashboard_has_low_stock = (await j('/dashboard/overview/', salesTok)).body.low_stock_alerts.map(a => a.name)
await cashier.goto(APP + '/products'); await cashier.waitForTimeout(2500); log.cashier_products_page = (await cashier.locator('main, body').first().innerText()).split('\n').filter(l => /access|permission|allowed|role/i.test(l)).join(' | ') || (await cashier.locator('h1').allInnerTexts()).join(' | ')
log.cashier_bell_unread = (await j('/notifications/unread-count/', salesTok)).body
log.stock_manager_sidebar = (await stockMgr.goto(APP + '/')) && (await stockMgr.waitForTimeout(2500), (await stockMgr.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean))
log.stock_manager_notifications = (await j('/notifications/', stockTok)).body.notifications.map(n => n.title)
log.audit = (await j('/audit-logs/?page_size=100', ownerTok)).body.results.map(e => `${e.action} by ${e.actor_email}`).reverse()
log.movements = (await j('/stock-movements/?page_size=100', ownerTok)).body.results.map(m => `${m.product_name} ${m.movement_type} ${m.quantity_delta} ${m.reference}`)
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); fs.writeFileSync(EVD + 'capture_log.json', JSON.stringify(log, null, 1)); await browser.close(); console.log(JSON.stringify(log, null, 1))
