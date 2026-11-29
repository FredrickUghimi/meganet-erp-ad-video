// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) talking to the REAL backend (Django + PostgreSQL,
// EMPTY throwaway database 'gs_demo'). Nothing is seeded: the first thing the script does is sign up through the real Create an Account screen.
// Flow, by clicking the real controls: sign up -> first screen (empty dashboard) -> Getting Started guide (help button) -> Business Settings
// (details, logo, currency, financial year, time zone, Save) -> New Customer -> Products & Services > Services > new service -> New Sale (customer chosen)
// -> Invoices list -> invoice page -> invoice PDF fetched from the real backend and rendered to PNG with pdftoppm.
// Desktop layout (1120 px wide, sidebar expanded), device scale 2. Currency symbols / country names are stripped from the page text, the version footer is removed.
// env: PLAYWRIGHT_PATH, SP (scratch dir outside the repo: demo_logo.png, downloads)
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
import crypto from 'node:crypto'
import { execFileSync } from 'node:child_process'
const APP = 'http://127.0.0.1:5173', API = 'http://127.0.0.1:8000/api/v1'
const HERE = new URL('./', import.meta.url).pathname, OUT = HERE + 'screens/', EVD = HERE + 'evidence/', SP = process.env.SP
const DSF = 2
const BAD = /[₦$€£¥₹]|Nigeria|Lagos|Abuja|NGN|\+234|naira|Africa\//i
execFileSync('python3', [HERE + 'make_demo_logo.py', SP + '/demo_logo.png'])
const browser = await chromium.launch()
const ctx = await browser.newContext({ viewport: { width: 1120, height: 820 }, deviceScaleFactor: DSF, colorScheme: 'light', acceptDownloads: true })
await ctx.addInitScript(() => {
  const scrub = () => { const w = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT); let n
    while ((n = w.nextNode())) if (!['SCRIPT', 'STYLE'].includes(n.parentNode.nodeName) && /[₦$€£]/.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(/[₦$€£]/g, '')
  }
  new MutationObserver(scrub).observe(document, { childList: true, subtree: true, characterData: true }); setInterval(scrub, 50) })
const p = await ctx.newPage(); p.on('pageerror', e => console.log('PAGE ERROR', e.message))
await p.route(/\/src\/lib\/currencies\.ts/, async r => { const res = await r.fetch(); let t = await res.text(); t = t.replace(/symbol: '[^']*'/g, "symbol: ''"); await r.fulfill({ response: res, body: t }) })
// Display-only rewrite of the Business Settings page source (dev server): the currency list shows plain codes and the time-zone list a neutral label,
// because the real lists name countries and cities. Values, saving and the real API calls are untouched.
await p.route(/\/src\/pages\/BusinessSettingsPage\.tsx/, async r => { const res = await r.fetch(); let t = await res.text()
  t = t.replace(/children: \[\s*currency\.name,\s*" \(",\s*currency\.symbol,\s*"\)"\s*\]/, 'children: currency.code').replace(/value: zone,\s*children: zone\s*\}/, 'value: zone,\n children: "Business time zone"\n }'); await r.fulfill({ response: res, body: t }) })
const clean = async () => { await p.addStyleTag({ content: '.ag-cell{overflow:visible !important;text-overflow:clip !important}' })
  await p.evaluate(() => { document.querySelectorAll('*').forEach(e => { if (e.children.length === 0 && /Backend (unavailable|\d)|Frontend \d/i.test(e.textContent || '')) e.remove() }) }) }
const shot = async (n) => { await clean(); await p.waitForTimeout(500)
  const t = await p.evaluate(() => { const c = document.body.cloneNode(true); const live = [...document.querySelectorAll('select')].map(s => s.selectedOptions[0]?.textContent || ''); c.querySelectorAll('select').forEach((s, i) => s.replaceWith(live[i])); return c.textContent }); if (BAD.test(t)) throw new Error('forbidden text on ' + n + ': ' + t.match(BAD)[0])
  await p.screenshot({ path: OUT + n + '.png', fullPage: false }); console.log('shot', n) }
const boxes = {}
const bx = async (k, sel, nth = 0) => { const b = await p.locator(sel).nth(nth).boundingBox(); if (!b) throw new Error('no box for ' + k); boxes[k] = { x: b.x * DSF, y: b.y * DSF, w: b.width * DSF, h: b.height * DSF } }
const log = { viewport: '1120x820 css px, scale ' + DSF }
const token = () => p.evaluate(() => localStorage.getItem('mega-net-erp:token'))
const api = async (path) => { const r = await fetch(API + path, { headers: { Authorization: 'Token ' + await token() } }); return r.json() }
const PW = 'Gs-' + crypto.randomBytes(12).toString('base64url') + '-9x'   // random, only ever on the scratch database, shown blurred

// 1. Sign-up screen (the real /register page; the backend has sign-up switched on for this local run)
await p.goto(APP + '/login'); await p.waitForTimeout(1500)
log.login_has_register_link = (await p.locator('a[href="/register"]').count()) > 0
await p.goto(APP + '/register'); await p.waitForSelector('#organizationName'); await p.waitForTimeout(800)
log.register_labels = (await p.locator('form.auth-form label').allInnerTexts()).map(t => t.trim()); log.register_title = await p.locator('form.auth-form h1').innerText()
await bx('reg_card', 'form.auth-form'); await shot('register_empty')
await p.fill('#organizationName', 'Demo Trading Company'); await p.fill('#businessName', 'Demo Trading Company'); await p.fill('#firstName', 'Sample'); await p.fill('#lastName', 'Owner'); await p.fill('#email', 'owner@sample.example'); await p.fill('#password', PW)
await p.locator('#password').blur(); await p.waitForTimeout(300)
for (const [k, id] of [['reg_org', '#organizationName'], ['reg_business', '#businessName'], ['reg_first', '#firstName'], ['reg_last', '#lastName'], ['reg_email', '#email'], ['reg_password', '#password']]) await bx(k, id)
await bx('reg_button', 'form.auth-form button[type=submit]'); await bx('reg_card', 'form.auth-form'); await shot('register_filled')

// 2. Register -> first screen
await p.click('form.auth-form button[type=submit]'); await p.waitForSelector('h1:has-text("Welcome")'); await p.waitForTimeout(2500)
log.after_signup_url = new URL(p.url()).pathname; log.dashboard_text = (await p.locator('main').innerText()).replace(/\s+/g, ' ')
log.sidebar_groups = (await p.locator('nav button').allInnerTexts()).map(t => t.trim()).filter(Boolean); log.sidebar_links = (await p.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean)
log.change_password_prompt = (await p.locator('text=/change (your )?password/i').count())
await bx('dash_welcome', 'h1:has-text("Welcome")'); await bx('dash_cards', '.dashboard-grid'); await bx('dash_cash', '.dashboard-sections'); await bx('help_btn', '[aria-label="Getting Started Guide"]'); await bx('dash_sidebar', 'nav')
await shot('dashboard_new')

// 3. The Getting Started guide (help button, top bar)
await p.click('[aria-label="Getting Started Guide"]'); await p.waitForSelector('.getting-started-dialog'); await p.waitForTimeout(600)
log.guide_title = await p.locator('#getting-started-title').innerText(); log.guide_steps = await p.locator('.getting-started-steps h4').allInnerTexts(); log.guide_download_btn = (await p.locator('.getting-started-download').innerText()).trim()
await bx('guide_dialog', '.getting-started-dialog'); await bx('guide_download', '.getting-started-download'); await bx('guide_title', '#getting-started-title'); await bx('guide_step1', '.getting-started-steps li', 0); await bx('guide_step2', '.getting-started-steps li', 1)
await shot('guide'); await p.keyboard.press('Escape'); await p.waitForTimeout(400)

// 4. Business Settings
await p.goto(APP + '/settings/business'); await p.waitForSelector('#settings-business-name'); await p.waitForTimeout(1200)
log.settings_before = { business_name: await p.inputValue('#settings-business-name'), address: await p.inputValue('#settings-address'), phone: await p.inputValue('#settings-phone'), email: await p.inputValue('#settings-email'), currency: await p.inputValue('#settings-currency'), fy_month: await p.inputValue('#settings-fy-start'), timezone: await p.inputValue('#settings-timezone') }
log.settings_sections = (await p.locator('.business-settings-layout h2').allInnerTexts()).map(t => t.trim()); log.settings_labels = (await p.locator('.business-settings-layout form label').allInnerTexts()).map(t => t.trim())
await p.selectOption('#settings-currency', 'USD'); await p.selectOption('#settings-fy-start', '1')
log.settings_timezone_left_as_default = await p.inputValue('#settings-timezone')  // shown on screen only as 'Business time zone'; the field is cropped out of the video
await p.fill('#settings-address', '12 Sample Street'); await p.fill('#settings-phone', '555 0100'); await p.fill('#settings-email', 'hello@sample.example')
for (const [k, sel, n] of [['set_name', '#settings-business-name'], ['set_address', '#settings-address'], ['set_phone', '#settings-phone'], ['set_email', '#settings-email'], ['set_form', '.business-settings-layout form'], ['set_preview', '[data-testid="document-preview"]'], ['set_preview_card', '.business-settings-layout section.card'], ['set_currency', '#settings-currency'], ['set_fy', '#settings-fy-start'], ['set_tz', '#settings-timezone'], ['set_save', '.business-settings-layout form button[type=submit]'], ['set_logo_input', '#settings-logo']]) await bx(k, sel, n || 0)
await bx('set_details_h2', '.business-settings-layout form h2', 0); await bx('set_logo_h2', '.business-settings-layout form h2', 1); await bx('set_money_h2', '.business-settings-layout form h2', 2)
await shot('settings_details')
await p.setInputFiles('#settings-logo', SP + '/demo_logo.png'); await p.waitForSelector('.document-preview-logo'); await p.waitForTimeout(600)
for (const [k, sel] of [['set_preview', '[data-testid="document-preview"]'], ['set_preview_card', '.business-settings-layout section.card'], ['set_preview_logo', '.document-preview-logo'], ['set_preview_name', '.document-preview-name'], ['set_form', '.business-settings-layout form'], ['set_currency', '#settings-currency'], ['set_fy', '#settings-fy-start'], ['set_tz', '#settings-timezone'], ['set_save', '.business-settings-layout form button[type=submit]'], ['set_logo_input', '#settings-logo']]) await bx(k, sel)
await bx('set_logo_h2', '.business-settings-layout form h2', 1); await bx('set_money_h2', '.business-settings-layout form h2', 2)
await shot('settings_filled')
await p.locator('#settings-fy-start').evaluate(e => e.scrollIntoView({ block: 'center' })); await p.waitForTimeout(500)
for (const [k, sel, n] of [['mon_h2', '.business-settings-layout form h2', 2], ['mon_currency', '#settings-currency'], ['mon_fy', '#settings-fy-start'], ['mon_tz', '#settings-timezone'], ['mon_form', '.business-settings-layout form']]) await bx(k, sel, n || 0)
await shot('settings_money')
await p.click('.business-settings-layout form button[type=submit]'); await p.waitForSelector('.form-status'); await p.waitForTimeout(800)
log.settings_status = await p.locator('.form-status').innerText(); await bx('set_status', '.form-status'); await bx('set_save', '.business-settings-layout form button[type=submit]'); await bx('set_form', '.business-settings-layout form')
await shot('settings_saved')
log.settings_api = Object.fromEntries(Object.entries(await api('/business-settings/')).filter(([k]) => k !== 'logo_data_url').concat([['has_logo', !!(await api('/business-settings/')).logo_data_url]]))

// 5. First customer
await p.goto(APP + '/customers'); await p.waitForSelector('text=No customers yet'); await p.waitForTimeout(600)
log.customers_empty_text = (await p.locator('.empty-state, main p').first().innerText().catch(() => '')).trim()
await p.click('button:has-text("New Customer")'); await p.waitForSelector('#customer-name'); await p.waitForTimeout(500)
await p.fill('#customer-name', 'Sample Customer Ltd'); await p.fill('#customer-phone', '555 0101'); await p.fill('#customer-email', 'cust@sample.example'); await p.fill('#customer-address', '5 Example Road'); await p.waitForTimeout(500)
log.customer_form_labels = (await p.locator('form.card label').allInnerTexts()).map(t => t.trim())
for (const [k, id] of [['cust_name', '#customer-name'], ['cust_phone', '#customer-phone'], ['cust_email', '#customer-email'], ['cust_address', '#customer-address'], ['cust_form', 'form.card']]) await bx(k, id)
await bx('cust_save', 'form.card button[type=submit]'); await shot('customer_form')
await p.click('form.card button[type=submit]'); await p.waitForSelector('.ag-row'); await p.setViewportSize({ width: 1400, height: 820 }); await p.waitForTimeout(1500)
await bx('cust_grid', '[aria-label="Customers"]'); await bx('cust_row', '.ag-row'); await shot('customer_added')
log.customers_row = (await p.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
await p.setViewportSize({ width: 1120, height: 820 })

// 6. First service (Products & Services > Services). A tracked product would need stock before it can be sold.
await p.goto(APP + '/products'); await p.waitForTimeout(1200)
await p.click('[role=tab]:has-text("Services")'); await p.waitForTimeout(600)
await p.locator('.page-header button').first().click(); await p.waitForSelector('#product-name'); await p.waitForTimeout(500)
await p.fill('#product-name', 'Monthly bookkeeping'); await p.fill('#product-price', '150'); await p.waitForTimeout(400)
log.service_form_labels = (await p.locator('form.card label').allInnerTexts()).map(t => t.trim()); log.service_form_sku_visible = (await p.locator('#product-sku').count()) > 0
for (const [k, id] of [['svc_name', '#product-name'], ['svc_price', '#product-price'], ['svc_form', 'form.card']]) await bx(k, id)
await bx('svc_save', 'form.card button[type=submit]'); await shot('service_form')
await p.click('form.card button[type=submit]'); await p.waitForSelector('.ag-row'); await p.setViewportSize({ width: 1400, height: 820 }); await p.waitForTimeout(1500)
await bx('svc_grid', '[aria-label="Services"]'); await bx('svc_row', '.ag-row'); await shot('service_added')
log.services_row = (await p.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
await p.setViewportSize({ width: 1120, height: 820 })
// what a tracked product does at first (for the report): open the Products tab form and read the hint
await p.goto(APP + '/products'); await p.waitForTimeout(1000); await p.locator('.page-header button').first().click(); await p.waitForSelector('#product-name'); log.product_form_hint = (await p.locator('form.card .form-hint, form.card p').allInnerTexts()).map(t => t.trim()).filter(Boolean); log.product_track_default = await p.locator('form.card input[type=checkbox]').isChecked()

// 7. First invoice = a sale to a named customer
await p.goto(APP + '/sales/new'); await p.waitForSelector('#sale-customer'); await p.waitForTimeout(1000)
log.sale_customer_options = await p.locator('#sale-customer option').allInnerTexts()
await p.selectOption('#sale-customer', { label: 'Sample Customer Ltd' })
await p.selectOption('select[aria-label="Product"]', { label: (await p.locator('select[aria-label="Product"] option').allInnerTexts()).find(t => /Monthly bookkeeping/.test(t)) }); await p.waitForTimeout(500)
log.sale_product_options = await p.locator('select[aria-label="Product"] option').allInnerTexts(); log.sale_unit_price_prefilled = await p.inputValue('input[aria-label="Unit price"]')
await p.waitForTimeout(400)
for (const [k, sel] of [['sale_date', '#sale-date'], ['sale_customer', '#sale-customer'], ['sale_product', 'select[aria-label="Product"]'], ['sale_qty', 'input[aria-label="Quantity"]'], ['sale_price', 'input[aria-label="Unit price"]'], ['sale_received', '#sale-amount-received'], ['sale_form', 'form.card']]) await bx(k, sel)
await bx('sale_total', '.summary-card-value'); await bx('sale_button', 'form.card button[type=submit]'); await shot('sale_form')
await p.click('form.card button[type=submit]'); await p.waitForURL('**/sales'); await p.waitForSelector('.ag-row'); await p.waitForTimeout(1200)
await bx('sales_grid', '[aria-label="Sales"]'); await bx('sales_row', '.ag-row'); await shot('sales_list')
log.sales_row = (await p.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
log.sales_page_headings = (await p.locator('.ag-header-cell-text').allInnerTexts())

// 8. Invoices list, the invoice, its PDF
await p.setViewportSize({ width: 1400, height: 820 }); await p.goto(APP + '/invoices'); await p.waitForSelector('.ag-row'); await p.waitForTimeout(1500)
log.invoices_no_create_button = (await p.locator('.page-header button, .page-header a').count()) === 0
log.invoices_headers = await p.locator('.ag-header-cell-text').allInnerTexts(); log.invoices_row = (await p.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
await bx('inv_grid', '[aria-label="Invoices"]'); await bx('inv_row', '.ag-row'); await shot('invoices_list')
await p.setViewportSize({ width: 1120, height: 820 }); await p.click('.ag-row a'); await p.waitForSelector('button:has-text("Download PDF")'); await p.waitForTimeout(1200)
log.invoice_page_text = (await p.locator('main').innerText()).replace(/\s+/g, ' ')
await bx('invd_title', 'h1'); await bx('invd_pdf_btn', 'button:has-text("Download PDF")'); await bx('invd_cards', '.dashboard-grid'); await shot('invoice_detail')
const [dl] = await Promise.all([p.waitForEvent('download'), p.click('button:has-text("Download PDF")')])
log.download_suggested_name = dl.suggestedFilename(); await dl.saveAs(SP + '/INV-000001.pdf')
const pdfBytes = fs.readFileSync(SP + '/INV-000001.pdf'); log.download_is_pdf = pdfBytes.slice(0, 4).toString() === '%PDF'; log.pdf_bytes = pdfBytes.length
fs.copyFileSync(SP + '/INV-000001.pdf', EVD + 'INV-000001.pdf')
execFileSync('pdftoppm', ['-r', '200', '-png', '-f', '1', '-l', '1', '-singlefile', SP + '/INV-000001.pdf', OUT + 'invoice_pdf'])
log.pdf_text = execFileSync('pdftotext', ['-layout', SP + '/INV-000001.pdf', '-']).toString()
log.pdf_pages = (execFileSync('pdfinfo', [SP + '/INV-000001.pdf']).toString().match(/Pages:\s+(\d+)/) || [])[1]

// 9. Evidence from the API (what was written to the audit trail, what exists now)
log.audit = (await api('/audit-logs/?page_size=100')).results.map(e => ({ action: e.action, actor: e.actor_email, object_type: e.object_type, metadata: e.metadata })).reverse()
log.receipts_count = (await api('/receipts/')).count; log.invoice_api = (await api('/invoices/')).results.map(i => ({ invoice_number: i.invoice_number, status: i.payment_status, total: i.total_amount, balance_due: i.balance_due, issue_date: i.issue_date, due_date: i.due_date }))
log.bank_accounts = (await api('/bank-accounts/')).results.map(b => b.name)
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); fs.writeFileSync(EVD + 'capture_log.json', JSON.stringify(log, null, 1)); await browser.close(); console.log(JSON.stringify(log, null, 1).slice(0, 5000))
