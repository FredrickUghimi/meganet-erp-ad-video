// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) at a DESKTOP layout
// (1280 wide, sidebar expanded). The backend is NOT run for these shots: every API call the page makes is
// answered here with fictional fixture data. The Audit Trail itself has NO screen in the web app today
// (README: "The Audit Trail is still API-only"), so what the trail holds is shown from the real API in
// screens/api_evidence.json instead (see seed_demo.py).
// Currency symbols are blanked, any "Backend unavailable" footer is removed.
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
const APP = 'http://127.0.0.1:5173', API = 'api.demo.test'
const OUT = new URL('./screens/', import.meta.url).pathname
const ALL = ['can_manage_settings','can_manage_users','can_view_audit_log','can_manage_accounting','can_view_accounting','can_manage_customers','can_manage_suppliers','can_manage_inventory','can_record_sales','can_manage_purchases','can_manage_expenses','can_record_payments','can_manage_quotations','can_manage_sales_returns','can_manage_purchase_returns','can_manage_projects','can_manage_employees','can_manage_payroll']
const mkRole = (id, name, on) => ({ id, name, ...Object.fromEntries(ALL.map(k => [k, on === 'all' || (on || []).includes(k)])) })
const roles = [mkRole(1, 'owner', 'all'), mkRole(2, 'admin', 'all'), mkRole(3, 'staff', []), mkRole(4, 'accountant', ['can_view_accounting','can_manage_accounting'])]
const user = { id: '1', email: 'owner@demo.example', first_name: 'Sample', last_name: 'Owner', role: 'owner',
  organization: { id: 1, name: 'Demo Trading Company', currency_code: 'USD', timezone: 'UTC' }, must_change_password: false }
const members = [
  { id: 1, user: 1, email: 'owner@demo.example', first_name: 'Sample', last_name: 'Owner', role: roles[0], is_active: true, joined_at: '2026-11-24T08:40:00Z' },
  { id: 2, user: 2, email: 'sample.user.a@demo.example', first_name: 'Sample', last_name: 'User A', role: roles[2], is_active: true, joined_at: '2026-11-24T08:46:00Z' },
  { id: 3, user: 3, email: 'sample.user.b@demo.example', first_name: 'Sample', last_name: 'User B', role: roles[3], is_active: true, joined_at: '2026-11-24T08:49:00Z' }]
const settings = { business_name: 'Demo Trading Company', address: '12 Sample Street', phone_number: '0800 000 0000', contact_email: 'hello@demo.example',
  currency_code: 'USD', currency_symbol: '', timezone: 'UTC', financial_year_start_month: 1, time_owner_self_approval: true, logo: null, logo_data_url: null, updated_at: '2026-11-27T09:50:00Z' }
const page_ = (r) => ({ count: r.length, next: null, previous: null, results: r })
const unmatched = new Set()
const browser = await chromium.launch()
const ctx = await browser.newContext({ viewport: { width: 1440, height: 760 }, deviceScaleFactor: 2, colorScheme: 'light' })
await ctx.addInitScript(() => localStorage.setItem('mega-net-erp:token', 'demo-token'))
await ctx.addInitScript(() => {
  const scrub = () => { const w = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) if (!['SCRIPT','STYLE'].includes(n.parentNode.nodeName) && n.nodeValue.includes('$')) n.nodeValue = n.nodeValue.replaceAll('$', '') }
  new MutationObserver(scrub).observe(document, { childList: true, subtree: true, characterData: true }); setInterval(scrub, 50) })
const pg = await ctx.newPage()
await pg.route(/\/src\/lib\/currencies\.ts/, async r => { const res = await r.fetch(); let t = await res.text(); t = t.replace(/symbol: '[^']*'/g, "symbol: ''"); await r.fulfill({ response: res, body: t }) })
await pg.route(`**://${API}/**`, async r => {
  const u = new URL(r.request().url()), p = u.pathname.replace('/api/v1', ''), m = r.request().method()
  const json = (b, s = 200) => r.fulfill({ status: s, contentType: 'application/json', headers: { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*' }, body: JSON.stringify(b) })
  if (m === 'OPTIONS') return json({})
  if (p === '/api/version/' || p === '/version/') return json({ version: '1.35.0' })
  if (p === '/auth/me/') return json(user)
  if (p === '/roles/') return json(page_(roles))
  if (p === '/users/') return json(page_(members))
  if (p === '/business-settings/') return json(settings)
  unmatched.add(m + ' ' + p); return json(page_([]))
})
const boxes = {}
const box = async (k, sel) => { boxes[k] = await pg.locator(sel).first().boundingBox() }
const shot = async (n) => { await pg.screenshot({ path: OUT + n + '.png' }); console.log('shot', n) }
const collapse = async () => { await pg.evaluate(() => document.querySelectorAll('*').forEach(e => { if (e.scrollHeight > e.clientHeight + 20 && e.getBoundingClientRect().left < 50 && e.getBoundingClientRect().width < 400) e.scrollTop = e.scrollHeight })); await pg.waitForTimeout(300) }
const widen = async () => { const h = pg.locator('.ag-header-cell', { hasText: 'Email' }).first().locator('.ag-header-cell-resize'); const b = await h.boundingBox(); if (b) { await pg.mouse.move(b.x + b.width / 2, b.y + b.height / 2); await pg.mouse.down(); await pg.mouse.move(b.x + 140, b.y + b.height / 2, { steps: 8 }); await pg.mouse.up() } await pg.waitForTimeout(300) }
const clean = () => pg.evaluate(() => { document.querySelectorAll('*').forEach(e => { if (e.children.length === 0 && /Backend unavailable/i.test(e.textContent || '')) e.remove() }) })
await pg.goto(APP + '/users'); await pg.waitForSelector('text=Sample User B'); await pg.waitForTimeout(800); await widen(); await clean(); await collapse(); await shot('users')
await pg.goto(APP + '/settings/business'); await pg.waitForSelector('text=Business Settings'); await pg.waitForTimeout(1000); await clean(); await collapse(); await shot('settings')
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); console.log(boxes, 'unmatched API calls:', [...unmatched])
await browser.close()
