// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) talking to the REAL backend
// (Django + PostgreSQL, throwaway database 'exp_demo', seeded by seed_demo.py). Desktop layout, sidebar expanded.
// Flow, by clicking the real buttons: expenses list -> bank balances before -> New Expense (category, paid from, amount)
// -> list and balances after -> two more expenses in other categories -> a payment account with too little money (refused)
// -> Expense Report with its chart -> dashboard (profit summary, cash, recent transactions).
// Currency symbols / country names are stripped from the page text, the version footer is removed.
// env: PLAYWRIGHT_PATH (node_modules path), TOKEN_FILE (outside the repo; owner, accountant tokens)
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
const APP = 'http://127.0.0.1:5173', API = 'http://127.0.0.1:8000/api/v1'
const HERE = new URL('./', import.meta.url).pathname, OUT = HERE + 'screens/', EVD = HERE + 'evidence/'
const [ownerTok, acctTok] = fs.readFileSync(process.env.TOKEN_FILE, 'utf8').trim().split('\n')
const BAD = /[₦$€£¥₹]|Nigeria|Lagos|Abuja|NGN|\+234|naira/i
const browser = await chromium.launch()
const mk = async (tok) => {
  const ctx = await browser.newContext({ viewport: { width: 2000, height: 1300 }, deviceScaleFactor: 1.5, colorScheme: 'light' })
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
const owner = await mk(ownerTok), acct = await mk(acctTok)
// remove the version footer; widen grid cells so no table text is cut off; keep the sidebar scrolled to the top
const clean = async (p) => { await p.addStyleTag({ content: '.ag-cell{overflow:visible !important;text-overflow:clip !important}' })
  await p.evaluate(() => { document.querySelectorAll('*').forEach(e => { if (e.children.length === 0 && /Backend (unavailable|\d)|Frontend \d/i.test(e.textContent || '')) e.remove() })
    document.querySelectorAll('nav, aside, .sidebar').forEach(e => { e.scrollTop = 0 }) }) }
const shot = async (n, p) => { await clean(p); await p.waitForTimeout(500)
  const t = await p.locator('body').innerText(); if (BAD.test(t)) throw new Error('forbidden text on ' + n + ': ' + t.match(BAD)[0])
  await p.screenshot({ path: OUT + n + '.png', fullPage: false }); console.log('shot', n) }
const boxes = {}
const bx = async (p, k, sel, nth = 0) => { const b = await p.locator(sel).nth(nth).boundingBox(); if (!b) throw new Error('no box for ' + k); boxes[k] = { x: b.x * 1.5, y: b.y * 1.5, w: b.width * 1.5, h: b.height * 1.5 } }
const rowOf = (name) => `.ag-row:has-text("${name}")`
const log = {}
const grid = async (p) => { await p.waitForSelector('.ag-row'); await p.waitForTimeout(900) }
const rows = async (p) => (await p.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
const balances = async (p) => { await p.goto(APP + '/banking'); await grid(p); return rows(p) }
const newExpense = async (p, { category, amount, date, desc, from }) => {
  await p.getByRole('button', { name: 'New Expense' }).click(); await p.waitForSelector('#expense-amount')
  await p.selectOption('#expense-category', { label: category }); await p.fill('#expense-amount', amount)
  if (date) await p.fill('#expense-date', date)
  await p.waitForFunction(() => document.querySelectorAll('#expense-bank-account option').length > 1)
  await p.selectOption('#expense-bank-account', { label: from }); await p.fill('#expense-description', desc); await p.waitForTimeout(400)
}

// 1. the expenses list before, and where the money sits before
await owner.goto(APP + '/expenses'); await grid(owner)
log.list_before = { rows: await rows(owner), sidebar: (await owner.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean), columns: (await owner.locator('.ag-header-cell').allInnerTexts()).map(t => t.trim()) }
await bx(owner, 'list_grid', '[aria-label="Expenses"]'); await bx(owner, 'new_btn', 'button:has-text("New Expense")'); await shot('expenses_list_before', owner)
log.banking_before = await balances(owner)
await bx(owner, 'bank_grid', '[aria-label="Bank Accounts"], [role="treegrid"], .ag-root-wrapper'); await shot('banking_before', owner)

// 2. record a new expense: category, amount, date, paid from, description
await owner.goto(APP + '/expenses'); await grid(owner)
await newExpense(owner, { category: 'Supplies', amount: '120', date: '2026-11-28', desc: 'Paper, Sample Supplier A', from: 'Sample Bank Current' })
log.form_labels = (await owner.locator('form.card label').allInnerTexts()).map(t => t.trim()); log.form_buttons = (await owner.locator('form.card button').allInnerTexts()).map(t => t.trim())
log.form_category_options = await owner.locator('#expense-category option').allInnerTexts(); log.form_paid_from_options = await owner.locator('#expense-bank-account option').allInnerTexts()
await bx(owner, 'form', 'form.card'); await bx(owner, 'form_category', '#expense-category'); await bx(owner, 'form_paidfrom', '#expense-bank-account'); await bx(owner, 'form_amount', '#expense-amount'); await shot('expense_form', owner)
await owner.getByRole('button', { name: 'Record Expense' }).click(); await owner.waitForSelector(rowOf('Paper, Sample')); await owner.waitForTimeout(900)
log.first_new_row = (await owner.locator(rowOf('Paper, Sample')).first().innerText()).replace(/\s+/g, ' ')
await bx(owner, 'new_row', rowOf('Paper, Sample')); await bx(owner, 'list_grid2', '[aria-label="Expenses"]'); await shot('expense_recorded', owner)

// 3. two more, in other categories, one paid in cash
await newExpense(owner, { category: 'Utilities', amount: '210', date: '2026-11-28', desc: 'Generator diesel', from: 'Sample Bank Current' })
await owner.getByRole('button', { name: 'Record Expense' }).click(); await owner.waitForSelector(rowOf('Generator diesel')); await owner.waitForTimeout(700)
await newExpense(owner, { category: 'Transport', amount: '95', date: '2026-11-28', desc: 'Courier fees', from: 'Cash in hand' })
await owner.getByRole('button', { name: 'Record Expense' }).click(); await owner.waitForSelector(rowOf('Courier fees')); await owner.waitForTimeout(900)
log.list_after = await rows(owner); await bx(owner, 'list_grid3', '[aria-label="Expenses"]'); await bx(owner, 'row_a', rowOf('Paper, Sample')); await bx(owner, 'row_b', rowOf('Generator diesel')); await bx(owner, 'row_c', rowOf('Courier fees')); await shot('expenses_list_after', owner)

// 4. the balances fall
log.banking_after = await balances(owner); await bx(owner, 'bank_grid2', '.ag-root-wrapper'); await shot('banking_after', owner)

// 5. a payment account with too little money: refused
await owner.goto(APP + '/expenses'); await grid(owner)
await newExpense(owner, { category: 'Rent', amount: '5000', date: '2026-11-28', desc: 'Rent for a second shop', from: 'Cash in hand' })
await owner.getByRole('button', { name: 'Record Expense' }).click(); await owner.waitForSelector('.form-error'); await owner.waitForTimeout(600)
log.refused_message = (await owner.locator('.form-error').first().innerText()); await bx(owner, 'refused_error', '.form-error'); await bx(owner, 'refused_form', 'form.card'); await shot('expense_refused', owner)

// 6. expense report: by category, largest first, with its chart (this month)
await owner.goto(APP + '/reports/expenses'); await owner.waitForSelector('text=Total Expenses'); await grid(owner); await owner.waitForTimeout(1200)
log.report_cards = (await owner.locator('.summary-card').allInnerTexts()).map(t => t.replace(/\n/g, ': ')); log.report_rows = await rows(owner)
await bx(owner, 'report_cards', '.dashboard-grid'); await bx(owner, 'report_chart', 'section.chart-card'); await bx(owner, 'report_grid', '[aria-label="Expenses by Category"]'); await shot('expense_report', owner)

// 7. dashboard: profit summary (expenses), cash, recent transactions
await owner.setViewportSize({ width: 2000, height: 1700 }); await owner.goto(APP + '/'); await owner.waitForSelector('text=Profit Summary'); await owner.waitForTimeout(1500)
log.dashboard_cards = (await owner.locator('.summary-card').allInnerTexts()).map(t => t.replace(/\n/g, ': '))
await bx(owner, 'dash_profit', '.summary-card:has-text("Profit Summary")'); await bx(owner, 'dash_cards', '.dashboard-grid')
const rt = owner.locator('section.card:has(h2:has-text("Recent Transactions"))'); if (await rt.count()) { await bx(owner, 'dash_recent', 'section.card:has(h2:has-text("Recent Transactions"))'); log.dashboard_recent = (await rt.innerText()).replace(/\n+/g, ' | ') }
await shot('dashboard', owner)

// evidence only (not in the video)
log.accountant_sidebar = (await acct.goto(APP + '/')) && (await acct.waitForTimeout(2500), (await acct.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean))
log.accountant_expenses_page = (await acct.goto(APP + '/expenses'), await acct.waitForTimeout(2500), (await acct.locator('main, body').first().innerText()).split('\n').filter(l => l.trim()).slice(0, 6).join(' | '))
log.audit = (await j('/audit-logs/?page_size=100', ownerTok)).body.results.map(e => `${e.action} by ${e.actor_email}`).reverse()
const sc = await j('/business-sentinel/scan/', ownerTok, { method: 'POST', body: '{}' }); log.sentinel = { count: sc.body.findings_count, summaries: sc.body.findings.map(f => f.summary.slice(0, 150)) }
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); fs.writeFileSync(EVD + 'capture_log.json', JSON.stringify(log, null, 1)); await browser.close(); console.log(JSON.stringify(log, null, 1))
