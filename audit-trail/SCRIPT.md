# Audit Trail tutorial (Mega-Net ERP Cloud): script, findings, claims

Video: `audit_trail_tutorial_voiced.mp4` (1280x720, 30 fps, libx264 crf 18, AAC; **74.8 s**). Voice `en-NG-AbeoNeural` (edge-tts), no music. Narration 162 words.
No country name or currency symbol is spoken or shown (the demo UI had `$` and symbols stripped).

Sources read: `mega-net-erp-cloud` @ 29e00f2, `mega-net-erp-cloud-web` @ 508f801.

## What the Audit Trail really is (from the code)
- `apps/audit/models.py` `AuditLog`: organization, actor (nullable), action, object_type, object_id, metadata (JSON), created_at. Newest first.
- `apps/audit/services.py` `record_audit_event(...)`: the only supported writer, called inside the action being audited.
- `apps/audit/views.py` `AuditLogViewSet`: List + Retrieve mixins only; `permission_classes = [CanViewAuditLog]`; scoped to the organization by the tenant manager. Page size 25 (`config/settings/base.py`).
- `apps/core/permissions.py` `CanViewAuditLog` = role flag `can_view_audit_log`. Seeded: **only Owner and Admin** have it (checked against a migrated database).
- `apps/audit/admin.py`: Django admin has add, change and delete permissions switched off.
- Tests `apps/audit/tests/test_audit.py`: PATCH and DELETE give 405; POST creates nothing. Ran green (46 tests across audit + business_settings).
- Web app: **no Audit Trail screen or menu.** `README.md` of the web repo: "The Audit Trail is still API-only." Administration shows only Users and Business Settings (`src/components/navConfig.ts`).

## Narration, scene by scene (scene length is max(planned, narration + 1 s))
| # | Time | Narration | Caption | Visual | Source of the claim |
|---|---|---|---|---|---|
| 0 | 0:00 | Meet the Audit Trail, in Mega-Net ERP Cloud. | Meet the Audit Trail | Title | - |
| 1 | 0:06 | A price changed. A user's role changed. And nobody knows who did it. | Something changed. Who did it? | Three cards | The problem statement (no claim about the product) |
| 2 | 0:16 | The Audit Trail keeps a record of key actions in your business. Only the Owner and Admin roles can open it. Every other role is refused. Today it is read through the system's data link, not a menu in the app. | A record of key actions / Owner and Admin only / Read through a data link (API) today | List of real API entries; role table + real 403; real Administration menu crop + the two endpoints | `AuditLogViewSet`; `CanViewAuditLog`; seeded roles (`accounts/migrations/0002_seed_roles.py` and later); real 403 captured in `screens/api_evidence.json`; web README "API-only"; `navConfig.ts` |
| 3 | 0:30 | Every entry says who did it, what they did, when, and which record it touched. Sign-ins, new users, role changes, settings, customers, invoices and payroll are recorded. | Who. What. When. Which record. / Sign-ins, roles, settings, customers, invoices, payroll | One real entry; category cards | `AuditLogSerializer` fields (actor_email, action, object_type, object_id, metadata, created_at); actions `login`, `login.failed`, `user.added`, `user.updated`, `settings.updated`, `customer.*`, `invoice.created`, `pay_setup.*`, `payroll_run.*` (`accounts/views.py`, `business_settings/views.py`, `customers/views.py`, `documents/views.py`, `payroll/views.py`) |
| 4 | 0:43 | Newest entries come first. Some changes also keep the before and after, like a payroll rate moving from eight to ten percent. Payroll entries name the person, never the salary. | Newest first / Before and after: 8 to 10 percent / Names, never salaries | List with newest highlighted; before/after cards; real pay-setup entry | `AuditLog.Meta.ordering = ["-created_at"]`; `PayrollRuleSetViewSet.perform_update` (`changes: {field: [before, after]}`); `settings.time_owner_self_approval_changed` (`from`/`to`); `PaySetupViewSet.update` comment + metadata `{"employee": name}`; `test_payroll.py:1036`; demo run found no salary in any entry |
| 5 | 0:54 | Nobody can quietly rewrite history. Entries cannot be edited or deleted through the app, even by the Owner. The system refuses. | No quiet rewrites / Cannot be edited or deleted through the app | Real 405 results for PATCH, PUT, DELETE, POST as Owner | Read-only viewset (405), `test_audit_log_cannot_be_updated_or_deleted_via_api`, `test_audit_log_records_are_read_only_even_for_owner`, real run in `api_evidence.json` |
| 6 | 1:06 | So owner, staff, accountant and auditor share one record they can trust. Learn more at meganet software dot com dot N G. | One record everyone can trust / meganetsoftware.com.ng | Close | Opinion / closing line |

Chapters: 0:00 Meet the Audit Trail, 0:06 The problem, 0:16 Where it lives and who can open it, 0:30 What each entry says, 0:43 Before and after, 0:54 Why it can't be rewritten, 1:06 Why it matters.

## Screens: what is real and what is not
- `screens/users.png`, `screens/settings.png`: the **real web front end** (Vite dev server of `mega-net-erp-cloud-web`) at a desktop layout (1440 px wide, sidebar expanded, 2x scale). The backend was not run for these: every API call was answered with **fixture data** by `capture.mjs`. Only the Administration menu crop from `users.png` is used in the video.
- `screens/api_evidence.json`: the **real Mega-Net API** (Django, PostgreSQL) driven by `seed_demo.py` on a throwaway database: real `GET audit-logs/`, a real 403 for a Staff user, real 405s for PATCH/PUT/DELETE/POST as the Owner. Event timestamps were spread over four days by a direct write to that throwaway database so the list looks like a week of work.
- The Audit Trail table, entry cards, role table and before/after cards are **drawn by `render.py` from that real JSON**. They are an illustration of the API data, **not** a screenshot of an app screen, because no such screen exists. The video labels them "Demo data".

## Build
1. `service postgresql start`; create database; `python manage.py migrate` (backend checkout).
2. `python manage.py shell < audit-trail/seed_demo.py` with `EVIDENCE_OUT=audit-trail/screens/api_evidence.json`.
3. Vite dev server with `VITE_API_BASE_URL=http://api.demo.test/api/v1`, then `node audit-trail/capture.mjs`.
4. `python3 -I audit-trail/voice.py <scratch>/voice`; `python3 audit-trail/render.py <scratch>` (add `--stills` for PNG checks).
