// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) talking to the REAL backend
// (Django + PostgreSQL, throwaway database 'users_demo', seeded by seed_demo.py). Desktop layout, sidebar expanded.
// Flow, by clicking the real buttons: Users list -> New User form (role list shown open) -> saved -> the new cashier signs in
// (token) and sees the small menu -> opens /users (sent back to the dashboard) -> Owner's full menu -> Deactivate a user ->
// an Admin looks at the Owner's row (no buttons). Audit entries are read from the API (the web app has no Audit Trail screen).
// Currency symbols / country names are stripped from the page text, the version footer is removed.
// env: PLAYWRIGHT_PATH, TOKEN_FILE (outside the repo; owner, cashier, admin tokens)
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
import crypto from 'node:crypto'
const APP = 'http://127.0.0.1:5173', API = 'http://127.0.0.1:8000/api/v1'
const HERE = new URL('./', import.meta.url).pathname, OUT = HERE + 'screens/', EVD = HERE + 'evidence/'
const [ownerTok, cashTok, adminTok] = fs.readFileSync(process.env.TOKEN_FILE, 'utf8').trim().split('\n')
const BAD = /[₦$€£¥₹]|Nigeria|Lagos|Abuja|NGN|\+234|naira/i
const browser = await chromium.launch()
const mk = async (tok, vw = 1500, vh = 1100) => {
  const ctx = await browser.newContext({ viewport: { width: vw, height: vh }, deviceScaleFactor: 1.5, colorScheme: 'light' })
  await ctx.addInitScript(t => localStorage.setItem('mega-net-erp:token', t), tok)
  await ctx.addInitScript(() => {
    const scrub = () => { const w = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT); let n
      while ((n = w.nextNode())) if (!['SCRIPT', 'STYLE'].includes(n.parentNode.nodeName) && /[₦$€£]/.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(/[₦$€£]/g, '') }
    new MutationObserver(scrub).observe(document, { childList: true, subtree: true, characterData: true }); setInterval(scrub, 50) })
  const pg = await ctx.newPage(); pg.on('pageerror', e => console.log('PAGE ERROR', e.message))
  await pg.route(/\/src\/lib\/currencies\.ts/, async r => { const res = await r.fetch(); let t = await res.text(); t = t.replace(/symbol: '[^']*'/g, "symbol: ''"); await r.fulfill({ response: res, body: t }) })
  return pg
}
const j = async (path, tok) => { const r = await fetch(API + path, { headers: { Authorization: 'Token ' + tok } }); if ([401, 403, 429].includes(r.status)) throw new Error(`HTTP ${r.status} on ${path}: ${await r.text()}`); return r.json() }
const owner = await mk(ownerTok), cash = await mk(cashTok), admin = await mk(adminTok)
const clean = async (p) => { await p.addStyleTag({ content: '.ag-cell{overflow:visible !important;text-overflow:clip !important} .ag-cell select{max-width:calc(100% - 8px)}' })
  await p.evaluate(() => { document.querySelectorAll('*').forEach(e => { if (e.children.length === 0 && /Backend (unavailable|\d)|Frontend \d/i.test(e.textContent || '')) e.remove() }) }) }
const shot = async (n, p) => { await clean(p); await p.waitForTimeout(500)
  const t = await p.locator('body').innerText(); if (BAD.test(t)) throw new Error('forbidden text on ' + n + ': ' + t.match(BAD)[0])
  await p.screenshot({ path: OUT + n + '.png', fullPage: false }); console.log('shot', n) }
const boxes = {}
const bx = async (p, k, sel, nth = 0) => { const b = await p.locator(sel).nth(nth).boundingBox(); if (!b) throw new Error('no box for ' + k); boxes[k] = { x: b.x * 1.5, y: b.y * 1.5, w: b.width * 1.5, h: b.height * 1.5 } }
const rowOf = (name) => `.ag-row:has-text("${name}")`
const log = {}
const grid = async (p) => { await p.waitForSelector('.ag-row'); await p.waitForTimeout(900) }
const rows = async (p) => (await p.locator('.ag-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '))
const menu = async (p) => (await p.locator('nav a').allInnerTexts()).map(t => t.trim()).filter(Boolean)
const groups = async (p) => (await p.locator('nav button').allInnerTexts()).map(t => t.trim()).filter(Boolean)

// 1. Owner: the Users page
await owner.goto(APP + '/users'); await grid(owner)
log.users_before = await rows(owner); log.owner_menu_users_page = await menu(owner); log.owner_groups = await groups(owner)
await bx(owner, 'users_grid', '[aria-label="Users"]'); await bx(owner, 'new_user_btn', 'button:has-text("New User")'); await shot('users_list', owner)

// 2. New User form, then the role choices shown open
const FAKE = 'Demo-' + crypto.randomBytes(9).toString('base64url') + '-x1'   // random, only ever on the scratch database, shown as dots
await owner.getByRole('button', { name: 'New User' }).click(); await owner.waitForSelector('#user-role')
await owner.fill('#user-first-name', 'Sample'); await owner.fill('#user-last-name', 'Newhire'); await owner.fill('#user-email', 'newhire@sample.example'); await owner.fill('#user-password', FAKE)
await owner.waitForTimeout(400)
log.form_labels = (await owner.locator('form.card label').allInnerTexts()).map(t => t.trim()); log.form_hint = (await owner.locator('form.card .form-hint').allInnerTexts()).map(t => t.trim())
log.role_options = await owner.locator('#user-role option').allInnerTexts()
await bx(owner, 'form_password', '#user-password'); await bx(owner, 'form', 'form.card'); await bx(owner, 'form_role', '#user-role'); await bx(owner, 'form_email', '#user-email'); await shot('new_user_form', owner)
await owner.evaluate(() => { const s = document.querySelector('#user-role'); s.size = s.options.length })
await owner.waitForTimeout(300); await bx(owner, 'form_roles_open', '#user-role'); await bx(owner, 'form_open', 'form.card'); await shot('new_user_roles', owner)
await owner.evaluate(() => { document.querySelector('#user-role').size = 0 })
await owner.selectOption('#user-role', { label: 'Sales Staff/Cashier' }); await owner.waitForTimeout(300); await bx(owner, 'form_chosen', 'form.card'); await shot('new_user_chosen', owner)
await owner.getByRole('button', { name: 'Save User' }).click(); await owner.waitForSelector(rowOf('Sample Newhire')); await owner.waitForTimeout(900)
log.users_after_add = await rows(owner); await bx(owner, 'users_grid2', '[aria-label="Users"]'); await bx(owner, 'row_new', rowOf('Sample Newhire')); await shot('user_added', owner)

// 3. The cashier signs in: small menu; then tries /users, /expenses, /settings -> sent back to the dashboard
await cash.goto(APP + '/'); await cash.waitForTimeout(3000)
log.cashier_menu = await menu(cash); log.cashier_groups = await groups(cash)
await bx(cash, 'cash_sidebar', 'nav'); await bx(cash, 'cash_dash', 'nav a:has-text("Dashboard")'); await bx(cash, 'cash_ann', 'nav a:has-text("Announcements")'); await bx(cash, 'cash_salesret', 'nav a:has-text("Sales Returns")'); await bx(cash, 'cash_saleshead', 'nav :text-is("Sales")'); await shot('cashier_dashboard', cash)
const collapseAll = async (p) => { for (let i = 0; i < 12; i++) { const b = p.locator('nav button[aria-expanded="true"]').first(); if (!(await b.count())) break; await b.click(); await p.waitForTimeout(120) } await p.waitForTimeout(400) }
await collapseAll(cash); await bx(cash, 'cashc_ann', 'nav a:has-text("Announcements")'); await bx(cash, 'cashc_hr', 'nav button:has-text("Human Resources")'); await bx(cash, 'cashc_support', 'nav button:has-text("Support")'); log.cashier_collapsed = await cash.locator('nav').innerText(); await bx(cash, 'cash_sidebar_c', 'nav'); await shot('cashier_menu_collapsed', cash)
log.cashier_redirects = {}
for (const path of ['/users', '/expenses', '/settings', '/banking', '/reports']) { await cash.goto(APP + path); await cash.waitForTimeout(1800); log.cashier_redirects[path] = new URL(cash.url()).pathname; }
await cash.goto(APP + '/users'); await cash.waitForTimeout(1800); await shot('cashier_forbidden', cash)

// 4. Owner's full menu for contrast (expand every group)
await owner.goto(APP + '/'); await owner.waitForTimeout(2500)
for (const b of await owner.locator('nav button[aria-expanded="false"]').all()) { await b.click().catch(() => {}); }
await owner.waitForTimeout(500); log.owner_menu = await menu(owner); log.owner_groups2 = await groups(owner)
await bx(owner, 'owner_sidebar', 'nav'); await shot('owner_dashboard', owner)
await collapseAll(owner); for (const [k, t] of [['ownc_ps', 'a:has-text("Products & Services")'], ['ownc_bank', 'a:has-text("Banking")'], ['ownc_newann', 'a:has-text("New announcement")'], ['ownc_hr', 'button:has-text("Human Resources")'], ['ownc_payroll', 'button:has-text("Payroll")'], ['ownc_admin', 'button:has-text("Administration")']]) await bx(owner, k, 'nav ' + t); log.owner_collapsed = await owner.locator('nav').innerText(); await bx(owner, 'owner_sidebar_c', 'nav'); await shot('owner_menu_collapsed', owner)

// 5. Deactivate the person who left
await owner.setViewportSize({ width: 1500, height: 1100 }); await owner.goto(APP + '/users'); await grid(owner)
await owner.locator(rowOf('Sample Leaver')).getByRole('button', { name: 'Deactivate' }).click(); await owner.waitForSelector(`${rowOf('Sample Leaver')} button:has-text("Reactivate")`); await owner.waitForTimeout(900)
log.users_after_deactivate = await rows(owner); await bx(owner, 'row_leaver', rowOf('Sample Leaver')); await bx(owner, 'users_grid3', '[aria-label="Users"]'); await shot('user_deactivated', owner)

// 6. Admin looks at the Owner's row (no Deactivate, no Reset, role is a fixed badge); and the Admin's own row is locked
await admin.goto(APP + '/users'); await grid(admin); log.admin_users = await rows(admin)
await bx(admin, 'admin_grid', '[aria-label="Users"]'); await bx(admin, 'admin_owner_row', rowOf('Sample Owner')); await bx(admin, 'admin_self_row', rowOf('Sample Admin')); await shot('admin_users', admin)
log.admin_role_options_owner_offered = await admin.evaluate(() => [...document.querySelectorAll('select[aria-label^="Role for"] option')].map(o => o.textContent).filter((v, i, a) => a.indexOf(v) === i))

// 6b. Role change from the Role dropdown in the grid (so the audit trail has one), Newhire: Sales Staff/Cashier -> Sales Manager
await owner.goto(APP + '/users'); await grid(owner)
await owner.selectOption('select[aria-label="Role for newhire@sample.example"]', { label: 'Sales Manager' }); await owner.waitForTimeout(1200)
log.role_changed_row = (await rows(owner)).find(r => r.includes('Newhire')).slice(0, 80)
// 7. Audit trail: no web screen -> read it through the API (real entries from this run)
const audit = (await j('/audit-logs/?page_size=100', ownerTok)).results.map(e => ({ action: e.action, actor: e.actor_email, object_type: e.object_type, object_id: e.object_id, metadata: e.metadata, created_at: e.created_at })).reverse()
log.audit = audit
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); fs.writeFileSync(EVD + 'capture_log.json', JSON.stringify(log, null, 1)); await browser.close(); console.log(JSON.stringify(log, null, 1).slice(0, 6000))
