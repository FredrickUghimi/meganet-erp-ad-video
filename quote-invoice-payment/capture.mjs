// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) talking to the REAL backend
// (Django + PostgreSQL, throwaway database 'qip_demo', seeded by seed_demo.py). Desktop layout, sidebar expanded.
// It performs the whole flow by clicking the real buttons as a Sales Staff user: new quotation -> Send to Customer ->
// Mark Accepted -> Convert to Invoice (with a deposit) -> New Payment for the rest -> receipt -> customer balance.
// Currency symbols / country names are stripped from the page text, the version footer is removed.
// env: PLAYWRIGHT_PATH (node_modules path), TOKEN_FILE (outside the repo; owner, sales-staff, inventory-manager tokens)
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
const APP = 'http://127.0.0.1:5173', API = 'http://127.0.0.1:8000/api/v1'
const HERE = new URL('./', import.meta.url).pathname, OUT = HERE + 'screens/', EVD = HERE + 'evidence/'
const [ownerTok, salesTok, stockTok] = fs.readFileSync(process.env.TOKEN_FILE, 'utf8').trim().split('\n')
const BAD = /[₦$€£¥₹]|Nigeria|Lagos|Abuja|NGN|\+234|naira/i
const CUSTOMER = 'Sample Customer A Ltd'
const browser = await chromium.launch()
const mk = async (tok) => {
  const ctx = await browser.newContext({ viewport: { width: 1500, height: 1120 }, deviceScaleFactor: 2, colorScheme: 'light', acceptDownloads: true })
  await ctx.addInitScript(t => localStorage.setItem('mega-net-erp:token', t), tok)
  await ctx.addInitScript(() => {
    const scrub = () => { const w = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT); let n
      while ((n = w.nextNode())) if (!['SCRIPT', 'STYLE'].includes(n.parentNode.nodeName) && /[₦$€£]/.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(/[₦$€£]/g, '') }
    new MutationObserver(scrub).observe(document, { childList: true, subtree: true, characterData: true }); setInterval(scrub, 50) })
  const pg = await ctx.newPage(); pg.on('pageerror', e => console.log('PAGE ERROR', e.message))
  await pg.route(/\/src\/lib\/currencies\.ts/, async r => { const res = await r.fetch(); let t = await res.text(); t = t.replace(/symbol: '[^']*'/g, "symbol: ''"); await r.fulfill({ response: res, body: t }) })
  return pg
}
const j = async (path, tok, opt = {}) => { const r = await fetch(API + path, { ...opt, headers: { Authorization: 'Token ' + tok, 'Content-Type': 'application/json' } }); return { status: r.status, body: await r.json().catch(() => null) } }
const pg = await mk(salesTok)
const clean = (p = pg) => p.evaluate(() => { document.querySelectorAll('*').forEach(e => { if (e.children.length === 0 && /Backend (unavailable|\d)|Frontend \d/i.test(e.textContent || '')) e.remove() })
  document.querySelectorAll('nav, aside, .sidebar').forEach(e => { e.scrollTop = 0 }) })
const shot = async (n, p = pg, dir = OUT) => { await clean(p); await p.waitForTimeout(500)
  const t = await p.locator('body').innerText(); if (BAD.test(t)) throw new Error('forbidden text on ' + n + ': ' + t.match(BAD)[0])
  await p.screenshot({ path: dir + n + '.png', fullPage: false }); console.log('shot', n) }
const boxes = {}
const bx = async (k, sel, nth = 0) => { const b = await pg.locator(sel).nth(nth).boundingBox(); if (!b) throw new Error('no box for ' + k); boxes[k] = { x: b.x * 2, y: b.y * 2, w: b.width * 2, h: b.height * 2 } }
const card = (title) => `.summary-card:has(.summary-card-title:text-is("${title}"))`
const log = {}

const custs = (await j('/customers/?page_size=100', salesTok)).body.results
const cid = custs.find(c => c.name === CUSTOMER).id

// 1. customer before: nothing owed
await pg.goto(APP + `/customers/${cid}`); await pg.waitForSelector(`text=Balance Owed`); await pg.waitForTimeout(600)
await bx('before_balance', card('Balance Owed')); log.balance_before = await pg.locator(card('Balance Owed')).innerText(); await shot('customer_before')

// 2. a new quotation with three lines
await pg.goto(APP + '/quotations/new'); await pg.waitForSelector('#quotation-customer'); await pg.waitForFunction(() => document.querySelectorAll('#quotation-customer option').length > 1)
await pg.selectOption('#quotation-customer', { label: CUSTOMER }); await pg.fill('#quotation-valid-until', '2026-12-28')
await pg.getByRole('button', { name: 'Add Line' }).click(); await pg.getByRole('button', { name: 'Add Line' }).click()
const items = [['Demo Widget Small (DW-S)', '10'], ['Demo Widget Large (DW-L)', '2'], ['Demo Setup Service', '1']]
for (const [i, [label, qty]] of items.entries()) { await pg.locator('[aria-label="Product"]').nth(i).selectOption({ label }); await pg.locator('[aria-label="Quantity"]').nth(i).fill(qty) }
await pg.fill('#quotation-notes', 'Delivery within 5 working days'); await pg.waitForTimeout(300)
await bx('form_lines', '.line-items'); await bx('form_total', '.form-row:has(.summary-card-value) .summary-card-value'); log.form_total = await pg.locator('.form-row .summary-card-value').first().innerText(); await shot('quote_form')
await pg.getByRole('button', { name: 'Save Quotation' }).click(); await pg.waitForURL(/\/quotations\/\d+$/); await pg.waitForSelector('text=Delivery within', { state: 'detached' }).catch(() => {}); await pg.waitForSelector('text=Demo Widget Small')
const qid = pg.url().split('/').pop(); log.quotation_id = qid
log.draft = { badge: await pg.locator('h1 .badge').innerText(), title: await pg.locator('h1').innerText() }
await bx('draft_badge', 'h1'); await bx('send_button', 'button:has-text("Send to Customer")'); await bx('pdf_button', 'button:has-text("Download PDF")'); await bx('lines_grid', 'section.card:has(h2:text-is("Lines"))'); await shot('quote_draft')

// 3. the real PDF download (the app's own file)
const [dl] = await Promise.all([pg.waitForEvent('download'), pg.getByRole('button', { name: 'Download PDF' }).click()])
await dl.saveAs(EVD + 'quotation-downloaded.pdf'); log.pdf_download = dl.suggestedFilename()

// 4. Send to Customer -> status sent
await pg.getByRole('button', { name: 'Send to Customer' }).click(); await pg.waitForSelector('h1 .badge:text-is("sent")')
log.after_send = await pg.locator('h1 .badge').innerText(); await bx('sent_badge', 'h1'); await bx('accept_button', 'button:has-text("Mark Accepted")'); await shot('quote_sent')
// 5. Mark Accepted -> convert form appears
await pg.getByRole('button', { name: 'Mark Accepted' }).click(); await pg.waitForSelector('h2:text-is("Convert to Invoice")')
log.after_accept = await pg.locator('h1 .badge').innerText(); await bx('accepted_badge', 'h1'); await shot('quote_accepted')
// 6. Convert, taking a deposit
await pg.fill('#convert-due-date', '2026-12-12'); await pg.fill('#convert-amount-received', '150'); await pg.waitForTimeout(500)
await bx('convert_form', 'form.card:has(h2:text-is("Convert to Invoice"))'); log.convert_bank_selected = await pg.locator('#convert-bank-account').evaluate(e => e.selectedOptions[0]?.textContent); await shot('convert_filled')
await pg.getByRole('button', { name: 'Convert to Invoice' }).last().click(); await pg.waitForURL(/\/invoices\/\d+$/); await pg.waitForSelector('text=Demo Widget Small'); await pg.waitForTimeout(600)
const iid = pg.url().split('/').pop(); log.invoice_id = iid
log.invoice = { title: await pg.locator('h1').innerText(), cards: (await pg.locator('.summary-card').allInnerTexts()).map(t => t.replace(/\n/g, ': ')), converted_from: await pg.locator('text=Converted from').count() }
await bx('invoice_head', 'h1'); await bx('invoice_cards', '.dashboard-grid'); await bx('invoice_lines', 'section.card:has(h2:text-is("Lines"))'); await shot('invoice_partly')

// 7. customer balance after the invoice
await pg.goto(APP + `/customers/${cid}`); await pg.waitForSelector('text=Balance Owed'); await pg.waitForTimeout(800)
await bx('mid_balance', card('Balance Owed')); log.balance_after_convert = await pg.locator(card('Balance Owed')).innerText(); await shot('customer_after_convert')

// 8. record the rest as a payment
await pg.goto(APP + '/payments'); await pg.getByRole('button', { name: 'New Payment' }).click(); await pg.waitForSelector('#payment-customer'); await pg.waitForFunction(() => document.querySelectorAll('#payment-customer option').length > 1)
await pg.selectOption('#payment-customer', { label: CUSTOMER }); await pg.fill('#payment-amount', '340'); await pg.selectOption('#payment-method', 'Bank Transfer'); await pg.waitForTimeout(700)
log.payment_bank_selected = await pg.locator('#payment-bank-account').evaluate(e => e.selectedOptions[0]?.textContent)
await bx('payment_form', 'form.card'); await shot('payment_form')
await pg.getByRole('button', { name: 'Record Payment' }).click(); await pg.waitForSelector(`text=From ${CUSTOMER}`); await pg.waitForTimeout(900)
await bx('payments_grid', '[aria-label="Payments"]'); await shot('payments_list')

// 9. receipts
await pg.goto(APP + '/receipts'); await pg.waitForSelector('a:has-text("RCT-000002")'); await pg.waitForTimeout(800); await bx('receipts_grid', '[aria-label="Receipts"]'); await shot('receipts_list')
await pg.locator('a:has-text("RCT-000002")').click(); await pg.waitForURL(/\/receipts\/\d+$/); await pg.waitForSelector('text=Bank Transfer'); await pg.waitForTimeout(500)
log.receipt = { title: await pg.locator('h1').innerText(), cards: (await pg.locator('.summary-card').allInnerTexts()).map(t => t.replace(/\n/g, ': ')) }
await bx('receipt_cards', '.dashboard-grid'); await bx('receipt_head', 'h1'); await shot('receipt_detail')

// 10. customer balance after the payment
await pg.goto(APP + `/customers/${cid}`); await pg.waitForSelector('text=Balance Owed'); await pg.waitForTimeout(800)
await bx('after_balance', card('Balance Owed')); log.balance_after_payment = await pg.locator(card('Balance Owed')).innerText(); await shot('customer_after_payment')
log.recent_sales_text_on_customer_page = (await pg.locator('section:has(h2:text-is("Recent Sales"))').innerText()).replace(/\n+/g, ' | ')

// evidence only (not in the video): the invoice after the on-account payment, a role without sales rights, the receipt list for the payment
await pg.goto(APP + `/invoices/${iid}`); await pg.waitForSelector('text=Balance Due'); await pg.waitForTimeout(700)
log.invoice_after_payment = { badge: await pg.locator('h1 .badge').innerText(), cards: (await pg.locator('.summary-card').allInnerTexts()).map(t => t.replace(/\n/g, ': ')) }
await pg.screenshot({ path: EVD + 'invoice-after-second-payment.png' })
const sp = await mk(stockTok); await sp.goto(APP + '/quotations'); await sp.waitForTimeout(2500)
log.no_permission_quotations_page = (await sp.locator('body').innerText()).split('\n').filter(l => l.trim()).slice(0, 40).join(' | ')
await sp.screenshot({ path: EVD + 'no-permission-quotations.png' })
await sp.goto(APP + '/payments'); await sp.waitForTimeout(2000); log.no_permission_payments_page = (await sp.locator('main, body').first().innerText()).split('\n').filter(l => /access|permission|allowed|role/i.test(l)).join(' | ')
const sidebar = async (p) => (await p.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean)
log.sidebar_sales_staff = await sidebar(pg); log.sidebar_inventory_manager = await sidebar(sp)
log.audit_via_api = (await j('/audit-logs/?page_size=100', ownerTok)).body.results.filter(e => /quotation|invoice|payment|receipt/.test(e.action)).map(e => `${e.action} by ${e.actor_email}`).reverse()
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); fs.writeFileSync(EVD + 'capture_log.json', JSON.stringify(log, null, 1)); await browser.close(); console.log(JSON.stringify(log, null, 1))
