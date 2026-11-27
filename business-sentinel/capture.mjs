// Captures the REAL Mega-Net ERP Cloud web UI (mega-net-erp-cloud-web, Vite dev server) at a desktop
// layout. The backend is NOT run: every API call is answered here with fictional demo data.
// Currency symbols are blanked in the served currencies module so no symbol shows on screen.
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || 'playwright')
import fs from 'node:fs'
const APP = 'http://127.0.0.1:5173', API = 'api.demo.test'
const OUT = new URL('./screens/', import.meta.url).pathname
const today = '2026-11-27'
const ALL = ['can_manage_settings','can_manage_users','can_view_audit_log','can_manage_accounting','can_view_accounting','can_manage_customers','can_manage_suppliers','can_manage_inventory','can_record_sales','can_manage_purchases','can_manage_expenses','can_record_payments','can_manage_quotations','can_manage_sales_returns','can_manage_purchase_returns','can_manage_projects','can_manage_employees','can_manage_payroll']
const role = { id: '1', name: 'owner', ...Object.fromEntries(ALL.map(k => [k, true])) }
const user = { id: '1', email: 'owner@demo.example', first_name: 'Demo', last_name: 'Owner', role: 'owner',
  organization: { id: 1, name: 'Demo Trading Co.', currency_code: 'NGN', timezone: 'UTC' }, must_change_password: false }
const F = (id, check_type, severity, summary, ago) => ({ id, check_type, severity, summary, details: {}, object_type: 'x', object_id: String(id), status: 'open',
  first_detected_at: `2026-11-${ago}T08:00:00Z`, last_detected_at: `2026-11-${ago}T08:00:00Z`, dismissed_by_email: null, dismissed_at: null })
let findings = [
  F(1, 'stale_receivable', 'critical', 'Sample Customer A Ltd owes 480000.00, overdue 74 days, with no payment ever recorded.', 26),
  F(2, 'unmatched_cash_movement', 'critical', 'Cash/Bank movement of 150000.00 (out) on 2026-11-12 (journal entry JE-41) has no matching sale, payment, or expense record.', 26),
  F(3, 'unexplained_stock_drop', 'warning', 'Demo Widget (DW-001) has 18 on hand, but its stock movement history only accounts for 30 — a drop with no matching sale, purchase return, or stock adjustment record.', 26),
  F(4, 'sale_without_invoice', 'info', 'Sale #212 to Sample Customer B Ltd on 2026-10-30 for 95000.00 has no invoice or receipt on file.', 26),
]
const overview = () => ({ generated_at: today,
  today_sales: { date: today, total_amount: '184500.00', count: 7 },
  sales_summary: { start_date: '2026-11-01', end_date: today, total_amount: '2460000.00', count: 96, average_sale: '25625.00' },
  recent_transactions: [
    { type: 'sale', id: 301, date: today, amount: '42000.00', label: 'Sale to Sample Customer C Ltd' },
    { type: 'payment', id: 88, date: today, amount: '60000.00', label: 'Payment from Sample Customer D Ltd' },
    { type: 'expense', id: 54, date: '2026-11-26', amount: '18500.00', label: 'Office supplies' }],
  low_stock_alerts: [{ product_id: 3, sku: 'DW-001', name: 'Demo Widget', quantity_on_hand: 18, reorder_level: 25 }],
  receivables: { as_of: today, total_outstanding: '1320000.00', overdue_90_plus: '0.00', top_customers: [
    { customer_id: 1, customer_name: 'Sample Customer A Ltd', outstanding: '480000.00' },
    { customer_id: 2, customer_name: 'Sample Customer B Ltd', outstanding: '310000.00' },
    { customer_id: 4, customer_name: 'Sample Customer E Ltd', outstanding: '220000.00' }] },
  payables: { as_of: today, total_outstanding: '640000.00', overdue_90_plus: '0.00', top_suppliers: [{ supplier_id: 1, supplier_name: 'Sample Supplier Ltd', outstanding: '380000.00' }] },
  cash_position: { balance: '2150000.00', is_negative: false, has_negative_accounts: false, accounts: [{ id: 1, name: 'Main account', balance: '2150000.00' }] },
  profit_summary: { start_date: '2026-11-01', end_date: today, total_income: '2460000.00', total_expenses: '1710000.00', net_profit: '750000.00' },
  alerts: [
    { type: 'low_stock', severity: 'warning', message: 'Demo Widget is low on stock (18 left, reorder at 25).' },
    { type: 'business_sentinel_findings', severity: 'warning', message: `${findings.length} unresolved issue(s) found by Business Sentinel — run a scan to review.` }] })
const page_ = (r) => ({ count: r.length, next: null, previous: null, results: r })
const unmatched = new Set()
const ASSIST = { answer: 'Sample Customer A Ltd owes you the most: 480,000.00. Next are Sample Customer B Ltd with 310,000.00 and Sample Customer E Ltd with 220,000.00.',
  tool_calls: [{ tool: 'get_receivables', arguments: {}, result: { total_outstanding: '1320000.00' } }] }

const browser = await chromium.launch()
const ctx = await browser.newContext({ viewport: { width: 1024, height: 540 }, deviceScaleFactor: 2, colorScheme: 'light' })
await ctx.addInitScript(() => localStorage.setItem('mega-net-erp:token', 'demo-token'))
await ctx.addInitScript(() => {
  const scrub = () => { const w = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) if (n.nodeValue.includes('₦')) n.nodeValue = n.nodeValue.replaceAll('₦', '') }
  new MutationObserver(scrub).observe(document, { childList: true, subtree: true, characterData: true }); setInterval(scrub, 50) })
const pg = await ctx.newPage()
// blank currency symbols so no symbol is drawn
await pg.route(/\/src\/lib\/currencies\.ts/, async r => {
  const res = await r.fetch(); let t = await res.text()
  t = t.replace(/symbol: '[^']*'/g, "symbol: ''"); await r.fulfill({ response: res, body: t }) })
await pg.route(`**://${API}/**`, async r => {
  const u = new URL(r.request().url()), p = u.pathname.replace('/api/v1', ''), m = r.request().method()
  const json = (b, s = 200) => r.fulfill({ status: s, contentType: 'application/json', headers: { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*' }, body: JSON.stringify(b) })
  if (m === 'OPTIONS') return json({})
  if (p === '/api/version/' || p === '/version/') return json({ version: '1.35.0' })
  if (p === '/auth/me/') return json(user)
  if (p === '/roles/') return json(page_([role]))
  if (p === '/dashboard/overview/') return json(overview())
  if (p === '/business-sentinel/findings/') return json(page_(findings))
  if (p === '/business-sentinel/scan/') return json({ findings_count: findings.length, findings })
  if (p === '/ai-assistant/ask/') return json(ASSIST)
  unmatched.add(m + ' ' + p); return json(page_([]))
})
const boxes = {}
const box = async (k, sel) => { const b = await pg.locator(sel).first().boundingBox(); boxes[k] = b }
const shot = async (n) => { await pg.screenshot({ path: OUT + n + '.png' }); console.log('shot', n) }
await pg.setViewportSize({ width: 1024, height: 1500 }); await pg.goto(APP + '/dashboard'); await pg.waitForSelector('text=Business Alerts');  await pg.waitForTimeout(800); await box('alertsCard', 'section.card:has(h2:text-is("Business Alerts"))'); await box('sentinelAlert', 'section.card:has(h2:text-is("Business Alerts")) li:has-text("Business Sentinel")'); await shot('dashboard')
await pg.setViewportSize({ width: 1024, height: 540 }); await pg.goto(APP + '/business-sentinel'); await pg.waitForSelector('text=Sample Customer A'); await pg.waitForTimeout(800); await box('dismiss', 'button:has-text("Dismiss")'); await box('runScan', 'button:has-text("Run Scan")'); await box('header', '.page-header'); await box('grid', '[class*=ag-root-wrapper]'); await shot('sentinel')
await pg.goto(APP + '/ai-assistant'); await pg.fill('#assistant-question', 'Who owes us the most money?'); await pg.click('button:has-text("Ask")')
await pg.waitForSelector('text=owes you the most'); await pg.waitForTimeout(500); await box('answer', 'li.card'); await box('form', 'form.card'); await box('head', '.page-header'); await shot('assistant')
fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(boxes, null, 1)); console.log(boxes)
console.log('unmatched API calls:', [...unmatched])
await browser.close()
