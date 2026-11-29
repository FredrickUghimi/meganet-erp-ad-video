// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) talking to the REAL backend
// (Django + PostgreSQL, throwaway database 'bal_demo', seeded by seed_demo.py). Desktop layout, sidebar expanded.
// Customer and Supplier Balances tutorial. Flow, by clicking the real links/controls: Customers list (Balance owed) -> biggest customer's page (Balance Owed)
// -> Suppliers list (Balance owed) -> dashboard (Money Owed to You / Money You Owe) -> Receivables and Payables reports -> the totals tie.
// Wide desktop viewport (1700 css px, sidebar expanded) so no table text is cut off.
// Currency symbols / country names are stripped from the page text, the version footer is removed.
// env: PLAYWRIGHT_PATH (node_modules path), TOKEN_FILE (outside the repo; owner, purchasing-staff, sales-staff tokens)
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
const APP = 'http://127.0.0.1:5173', API = 'http://127.0.0.1:8000/api/v1'
const HERE = new URL('./', import.meta.url).pathname, OUT = HERE + 'screens/', EVD = HERE + 'evidence/'
const [ownerTok, salesTok, buyerTok] = fs.readFileSync(process.env.TOKEN_FILE, 'utf8').trim().split('\n')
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



const num = (s) => Number(String(s).replace(/,/g, ''))
const tie = (what, a, b) => { if (Math.abs(a - b) > 0.004) throw new Error(`DOES NOT TIE: ${what}: ${a} vs ${b}`); }
const gridBalances = async (p, balHeader) => { // name -> number, read from the visible cells
  const out = {}; for (const r of await p.locator('.ag-row:not(.ag-row-pinned)').all()) { const t = (await r.innerText()).split('\n').map(x => x.trim()).filter(Boolean); out[t[0]] = num(t[t.length - 1]) } return out }

// 1. customers list: Balance owed per customer
await owner.goto(APP + '/customers'); await grid(owner); await owner.waitForTimeout(600)
log.customers = await rows(owner); log.customer_columns = await owner.locator('.ag-header-cell-text').allInnerTexts()
log.customer_balances = await gridBalances(owner)
await bx(owner, 'cust_grid', '[aria-label="Customers"]'); await bx(owner, 'cust_header', '.ag-header')
for (const k of ['A', 'B', 'C']) await bx(owner, 'cust_row_' + k, rowOf(`Sample Customer ${k} Ltd`))
for (const [i, n] of log.customer_columns.entries()) await bx(owner, 'cust_col_' + i, '.ag-header-cell', i)
await shot('customers_list', owner)

// 2. the biggest debtor: open Customer A from the list
await owner.getByRole('link', { name: 'Sample Customer A Ltd' }).click(); await owner.waitForSelector('text=Balance Owed'); await owner.waitForTimeout(1500)
log.customer_page = (await owner.locator('main, .page').first().innerText()).replace(/\n+/g, ' | ')
await bx(owner, 'cp_title', 'h1'); await bx(owner, 'cp_balance_card', '.summary-card'); await shot('customer_page', owner)

// 3. suppliers list
await owner.goto(APP + '/suppliers'); await grid(owner); await owner.waitForTimeout(600)
log.suppliers = await rows(owner); log.supplier_columns = await owner.locator('.ag-header-cell-text').allInnerTexts(); log.supplier_balances = await gridBalances(owner)
await bx(owner, 'sup_grid', '[aria-label="Suppliers"]'); await bx(owner, 'sup_header', '.ag-header')
for (const k of ['A', 'B', 'C']) await bx(owner, 'sup_row_' + k, rowOf(`Sample Supplier ${k} Ltd`))
for (const [i, n] of log.supplier_columns.entries()) await bx(owner, 'sup_col_' + i, '.ag-header-cell', i)
await shot('suppliers_list', owner)

// 4. dashboard cards
await owner.goto(APP + '/'); await owner.waitForSelector('text=Money You Owe'); await owner.waitForTimeout(1800)
log.dashboard = await cards(owner)
await bx(owner, 'dash_owed_to_you', '.summary-card:has-text("Money Owed to You")'); await bx(owner, 'dash_you_owe', '.summary-card:has-text("Money You Owe")'); await bx(owner, 'dash_grid', '.dashboard-grid'); await shot('dashboard', owner)

// 5. the two reports
await owner.goto(APP + '/reports/receivables'); await grid(owner); await owner.waitForTimeout(800)
log.receivables_page = (await owner.locator('main, .page').first().innerText()).replace(/\n+/g, ' | '); log.receivables_rows = await rows(owner)
log.receivables_columns = await owner.locator('.ag-header-cell-text').allInnerTexts(); log.receivables_pinned_total = (await owner.locator('.ag-row-pinned').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
await bx(owner, 'rec_title', 'h1'); await bx(owner, 'rec_grid', '[aria-label="Receivables"]'); await bx(owner, 'rec_header', '.ag-header'); for (const [i] of log.receivables_columns.entries()) await bx(owner, 'rec_col_' + i, '.ag-header-cell', i)
for (const k of ['A', 'B']) await bx(owner, 'rec_row_' + k, rowOf(`Sample Customer ${k} Ltd`)); await bx(owner, 'rec_total', '.ag-row-pinned'); await shot('receivables', owner)
await owner.goto(APP + '/reports/payables'); await grid(owner); await owner.waitForTimeout(800)
log.payables_page = (await owner.locator('main, .page').first().innerText()).replace(/\n+/g, ' | '); log.payables_rows = await rows(owner)
log.payables_columns = await owner.locator('.ag-header-cell-text').allInnerTexts(); log.payables_pinned_total = (await owner.locator('.ag-row-pinned').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
await bx(owner, 'pay_title', 'h1'); await bx(owner, 'pay_grid', '[aria-label="Payables"]'); await bx(owner, 'pay_header', '.ag-header'); for (const [i] of log.payables_columns.entries()) await bx(owner, 'pay_col_' + i, '.ag-header-cell', i)
for (const k of ['A', 'B']) await bx(owner, 'pay_row_' + k, rowOf(`Sample Supplier ${k} Ltd`)); await bx(owner, 'pay_total', '.ag-row-pinned'); await shot('payables', owner)

// 6. the closing check: every figure comes from the screens above; the capture stops if any of them does not tie
const sumC = Object.values(log.customer_balances).reduce((a, b) => a + b, 0), sumS = Object.values(log.supplier_balances).reduce((a, b) => a + b, 0)
const dashOwed = num(log.dashboard.find(t => t.startsWith('Money Owed to You')).split(': ')[1]), dashOwe = num(log.dashboard.find(t => t.startsWith('Money You Owe')).split(': ')[1])
const recTotal = num(log.receivables_pinned_total[0].split(' ')[1]), payTotal = num(log.payables_pinned_total[0].split(' ')[1])
tie('customer balances list = Money Owed to You', sumC, dashOwed); tie('customer balances list = Receivables total', sumC, recTotal)
tie('supplier balances list = Money You Owe', sumS, dashOwe); tie('supplier balances list = Payables total', sumS, payTotal)
tie('customer page card = customers list row', num(log.customer_page.match(/Balance Owed \| ([\d,.]+)/)[1]), log.customer_balances['Sample Customer A Ltd'])
for (const [n, v] of Object.entries(log.customer_balances)) { const row = log.receivables_rows.find(r => r.startsWith(n)); if (v !== 0) tie('Receivables row ' + n, num(row.split(' ')[row.split(' ').length > 0 ? n.split(' ').length : 0]), v) }
for (const [n, v] of Object.entries(log.supplier_balances)) { const row = log.payables_rows.find(r => r.startsWith(n)); if (v !== 0) tie('Payables row ' + n, num(row.split(' ')[n.split(' ').length]), v) }
log.ties = { customer_balances_sum: sumC, money_owed_to_you: dashOwed, receivables_total: recTotal, supplier_balances_sum: sumS, money_you_owe: dashOwe, payables_total: payTotal }

// evidence only (not in the video): which roles see which of these screens
const sid = (await j('/suppliers/', ownerTok)).results.find(s => s.name === 'Sample Supplier A Ltd').id
const nav = async (p) => (await p.goto(APP + '/'), await p.waitForTimeout(2500), (await p.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean))
log.sales_sidebar = await nav(sales); log.buyer_sidebar = await nav(buyer)
for (const [who, pg] of [['sales', sales], ['buyer', buyer]]) { log[who + '_dashboard_cards'] = await cards(pg)
  for (const path of ['/customers', '/suppliers', '/reports/receivables', '/reports/payables']) { await pg.goto(APP + path); await pg.waitForTimeout(2200); log[`${who}_${path}`] = pg.url().replace(APP, '') + ' | ' + (await pg.locator('main, .page').first().innerText().catch(() => '')).replace(/\n+/g, ' ').slice(0, 160) } }
log.audit_count = (await j('/audit-logs/?page_size=100', ownerTok)).results.length
log.api_balances = { customers: (await j('/customers/', ownerTok)).results.map(s => `${s.name}: ${s.balance}`), suppliers: (await j('/suppliers/', ownerTok)).results.map(s => `${s.name}: ${s.balance}`) }
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); fs.writeFileSync(EVD + 'capture_log.json', JSON.stringify(log, null, 1)); await browser.close(); console.log(JSON.stringify(log.ties, null, 1))
