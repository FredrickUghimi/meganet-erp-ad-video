// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) talking to the REAL backend
// (Django + PostgreSQL, throwaway database 'ss_demo', seeded by seed_demo.py). Desktop layout, sidebar expanded.
// Supplier Statements tutorial. Flow, by clicking the real links/controls: suppliers list -> supplier page (Balance Owed, Statement link)
// -> statement (this financial year) -> Period choice (custom range with an opening balance) -> dashboard (Money You Owe).
// Wide desktop viewport (1700 css px, sidebar expanded) so no table text is cut off.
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
  const ctx = await browser.newContext({ viewport: { width: 1700, height: 1000 }, deviceScaleFactor: 2, colorScheme: 'light' })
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
  const cut = await p.evaluate(() => [...document.querySelectorAll('.ag-cell-value, .ag-header-cell-text')].filter(e => e.scrollWidth > e.clientWidth + 3).map(e => e.innerText))
  if (cut.length) throw new Error('cut-off table text on ' + n + ': ' + cut.join(' | '))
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


// 1. suppliers list: Balance owed per supplier
await owner.goto(APP + '/suppliers'); await grid(owner); await owner.waitForTimeout(600)
log.suppliers = await rows(owner); await bx(owner, 'suppliers_grid', '[aria-label="Suppliers"]'); await bx(owner, 'supplier_a_row', rowOf('Sample Supplier A Ltd')); await shot('suppliers_list', owner)

// 2. supplier page: Balance Owed and the Statement link
await owner.getByRole('link', { name: 'Sample Supplier A Ltd' }).click(); await owner.waitForSelector('text=Balance Owed'); await owner.waitForTimeout(1200)
log.supplier_page = (await owner.locator('main, .page').first().innerText()).replace(/\n+/g, ' | ')
await bx(owner, 'balance_card', '.summary-card'); await bx(owner, 'statement_link', 'a:has-text("Statement")'); await bx(owner, 'recent_card', 'section.card'); await shot('supplier_page', owner)

// 3. statement, default period (this financial year)
await owner.getByRole('link', { name: 'Statement' }).click(); await owner.waitForSelector('text=Closing balance'); await owner.waitForSelector(rowOf('PAYMENT-2')); await owner.waitForTimeout(1500)
log.statement_url = owner.url(); log.statement_default = (await owner.locator('main, .page').first().innerText()).replace(/\n+/g, ' | ')
log.statement_columns = await owner.locator('.ag-header-cell-text').allInnerTexts(); log.period_options = await owner.locator('#period-preset option').allInnerTexts()
log.statement_rows = await rows(owner)
await bx(owner, 'st_title', 'h1'); await bx(owner, 'st_period', '#period-preset'); await bx(owner, 'st_range', '.list-item-meta'); await bx(owner, 'st_grid', '[aria-label="Statement"]')
for (const [k, r] of [['p1', 'PURCHASE-2'], ['pay1', 'PAYMENT-1'], ['p2', 'PURCHASE-3'], ['ret', 'PRET-1'], ['pay2', 'PAYMENT-2']]) await bx(owner, 'row_' + k, rowOf(r))
await bx(owner, 'row_open', rowOf('Opening balance')); await bx(owner, 'row_close', rowOf('Closing balance')); await bx(owner, 'st_header', '.ag-header'); for (const [i, n] of ['date', 'ref', 'desc', 'debit', 'credit', 'bal'].entries()) await bx(owner, 'col_' + n, '.ag-header-cell', i)
await shot('statement_full', owner)

// 4. Period choice: custom range 15 Nov - 29 Nov, the opening balance carries in
await owner.selectOption('#period-preset', 'custom'); await owner.waitForSelector('#period-start-date')
await owner.fill('#period-start-date', '2026-11-15'); await owner.fill('#period-end-date', '2026-11-29'); await owner.waitForSelector(rowOf('PRET-1')); await owner.waitForTimeout(1500)
await owner.waitForFunction(() => !document.body.innerText.includes('PURCHASE-2'))
log.statement_custom = (await owner.locator('main, .page').first().innerText()).replace(/\n+/g, ' | '); log.statement_custom_rows = await rows(owner)
await bx(owner, 'c_period_card', 'div.card.form-row'); await bx(owner, 'c_start', '#period-start-date'); await bx(owner, 'c_end', '#period-end-date'); await bx(owner, 'c_range', '.list-item-meta'); await bx(owner, 'c_grid', '[aria-label="Statement"]')
await bx(owner, 'c_open', rowOf('Opening balance')); await bx(owner, 'c_close', rowOf('Closing balance')); await bx(owner, 'c_ret', rowOf('PRET-1')); await bx(owner, 'c_pay2', rowOf('PAYMENT-2')); await shot('statement_period', owner)

// 5. dashboard: Money You Owe
await owner.goto(APP + '/'); await owner.waitForSelector('text=Money You Owe'); await owner.waitForTimeout(1500)
log.dashboard = await cards(owner); await bx(owner, 'dash_owe', '.summary-card:has-text("Money You Owe")'); await bx(owner, 'dash_cards', '.dashboard-grid'); await shot('dashboard', owner)
await owner.goto(APP + '/reports/payables'); await grid(owner); log.payables = await rows(owner); await bx(owner, 'payables_grid', '[aria-label="Payables"]'); await shot('payables', owner)
await owner.goto(APP + '/reports'); await owner.waitForTimeout(1500); log.reports_index_statement_cards = (await owner.locator('a:has-text("Statements")').allInnerTexts()).map(t => t.replace(/\n+/g, ' | '))

// evidence only (not in the video): the Statement link for a role that can manage suppliers but cannot view accounting
await buyer.goto(APP + '/suppliers'); await buyer.waitForTimeout(2500); log.buyer_sidebar = (await buyer.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean)
const sid = (await j('/suppliers/', ownerTok)).results.find(s => s.name === 'Sample Supplier A Ltd').id
await buyer.goto(APP + '/suppliers/' + sid); await buyer.waitForTimeout(2500); log.buyer_supplier_page_url = buyer.url(); log.buyer_sees_statement_link = await buyer.locator('a:has-text("Statement")').count()
log.buyer_supplier_page_text = (await buyer.locator('main, .page').first().innerText()).replace(/\n+/g, ' | ')
await buyer.goto(APP + '/suppliers/' + sid + '/statement'); await buyer.waitForTimeout(2500); log.buyer_statement_url_after_direct_visit = buyer.url()
log.sales_sidebar = (await sales.goto(APP + '/')) && (await sales.waitForTimeout(2500), (await sales.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean))
log.audit = (await j('/audit-logs/?page_size=100', ownerTok)).results.map(e => `${e.action} by ${e.actor_email}`).reverse()
log.final_balances = { suppliers: (await j('/suppliers/', ownerTok)).results.map(s => `${s.name}: ${s.balance}`), cash: (await j('/bank-accounts/', ownerTok)).results.map(a => `${a.name}: ${a.current_balance}`) }
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); fs.writeFileSync(EVD + 'capture_log.json', JSON.stringify(log, null, 1)); await browser.close(); console.log(JSON.stringify(log, null, 1))
