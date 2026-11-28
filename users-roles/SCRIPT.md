# Users, Roles and Permissions tutorial: voiceover, scene plan, claims

"Give a cashier only what they need." 80.4 s, 1280x720, 30 fps, libx264 crf 18 + AAC. Voice en-NG-AbeoNeural, 191 words.
Scene length = max(planned, narration + 0.4 s lead + 1 s). Sources read: `mega-net-erp-cloud` @ 29e00f2 and `mega-net-erp-cloud-web` (shallow clone, main).

| # | Start | Scene | Narration (one line per sentence) | Caption | Screen |
|---|-------|-------|-----------------------------------|---------|--------|
| 0 | 0:00 | Title | Users, roles and permissions, in Mega-Net ERP Cloud. | Give a cashier only what they need | drawn |
| 1 | 0:05 | Problem | One login for everyone? / Or every employee seeing everything? / Then nobody knows who did what. | One login for everyone? / Everyone sees everything? / Who did what? | drawn |
| 2 | 0:13 | Add a user, pick a role | To add someone, open Users and choose New User. / Type their name, email and a first password. They must change it when they first sign in. / Then pick a role. The roles are fixed, and you cannot make your own. / For a cashier, pick Sales Staff or Cashier. | Users, then New User / Name, email, first password / Pick a role: fixed list / Sales Staff/Cashier | real (Users page, New User form with the role list opened, new row); password field blurred |
| 3 | 0:32 | Cashier vs owner menu | The cashier sees customers, sales, invoices and receipts. / No banking, no payroll, no settings. / The owner sees everything. | Cashier: customers, sales, invoices / No banking. No payroll. No settings. / The owner sees everything | real sidebar crops (cashier and owner); the check list and labels drawn from the real menu text |
| 4 | 0:43 | Forbidden page | A cashier who types the address of a page they cannot use is sent back to the dashboard. / The server refuses them too, not just the menu. | Sent back to the dashboard / The server says no too | real dashboard after the redirect; the address strip and the answers card are drawn from real captured results (api_probe.json) |
| 5 | 0:52 | Deactivate, protections | When someone leaves, choose Deactivate. They can no longer sign in or reach your data, and you can reactivate them later. / Only an Owner can change an Owner, and nobody can deactivate themselves. | Deactivate when someone leaves / Owners are protected | real Users page (Inactive badge, Reactivate); real Admin view (no buttons on the Owner row, own row locked) |
| 6 | 1:05 | Audit trail | New users, role changes and sign-ins are all written to the audit trail. / Today it is read through the system's data link, not a menu. | Everything is recorded / Read through the data link | drawn from real audit entries of this run (the web app has no Audit Trail screen) |
| 7 | 1:14 | Close | Give each person only what they need. / Learn more at meganet software dot com dot N G. | Only what they need / meganetsoftware.com.ng | drawn |

Narration vs scene length: see `voice_timings.json` (planned vs narration; every scene is at least narration + 1.4 s).
Chapters (match the render): 0:00, 0:05, 0:13, 0:32, 0:43, 0:52, 1:05, 1:14. Total 80.4 s.

## Claims and where each comes from
| Claim | Source |
|---|---|
| Users page lists name, email, role, joined, actions; New User form: first/last name, email, password, role | web `src/pages/UsersListPage.tsx`; capture_log `form_labels`, `users_before` |
| Password is a first password; the person must change it at first sign-in; there is no email invite | form hint text on screen; `MembershipWriteSerializer.create` sets `must_change_password=True`; api_probe `new_user_login_must_change_password`, `keep_new_user_gets_blocked` (403 `password_change_required`) |
| Roles are a fixed set, you cannot make your own | `apps/accounts/models.py` `Role` ("predefined, system-wide"); `RoleViewSet` is list/retrieve only; api_probe `roles_post_create_custom` and `roles_patch` both 405 |
| "Sales Staff/Cashier" is the cashier role | `Role.NAME_CHOICES` label; web `lib/permissions.ts`; on-screen role list |
| Role list offers Purchasing, Inventory Manager, HR Manager, Accountant, Admin, Sales Manager, Sales Staff/Cashier (not Owner, not Staff) | web `src/lib/roles.ts` `ASSIGNABLE_ROLE_NAMES`; capture_log `role_options` |
| Cashier sees customers, sales, quotations, invoices, receipts, sales returns | capture_log `cashier_menu`; flags of `sales_staff` in api_probe `role_flags_true` |
| Cashier has no Banking, Products & Services, Payroll, Administration (Users, Business Settings) | capture_log `cashier_collapsed` vs `owner_collapsed`; `navConfig.ts` permission flags |
| Typing a forbidden address sends the cashier to the dashboard | `RequirePermission.tsx` (`<Navigate to="/" replace />`); capture_log `cashier_redirects` (/users, /expenses, /settings, /banking -> /) |
| The server refuses too | api_probe `cashier_get_users`, `cashier_get_audit_logs`, `cashier_get_expenses`, `cashier_get_journal`, `cashier_get_employees` all 403 "Your role does not grant access to this resource."; `cashier_get_sales` 200 |
| Deactivate: Inactive badge, Reactivate button | on-screen; `UsersListPage.tsx` `handleToggleActive` |
| Deactivated: cannot sign in, cannot reach business data | api_probe `deactivated_login_again` 400, `deactivated_token_get_sales` 403, `..._dashboard` 403, `..._receipts` 403 (but see risks: `/auth/me/` still answers 200 and the token row stays) |
| Only an Owner can change an Owner | `services.py` `ensure_can_modify_membership`; api_probe `admin_deactivates_owner`, `admin_demotes_owner`, `admin_deletes_owner`, `admin_resets_owner_password`, `admin_creates_owner`, `admin_promotes_cashier_to_owner` all 403; web hides the buttons on the Owner row (on-screen) |
| Nobody can deactivate themselves | `ensure_can_modify_membership` (also covers own role change and removal); api_probe `owner_deactivates_self`, `admin_deactivates_self`, `admin_changes_own_role` 403; web disables the button |
| New users, role changes and sign-ins are audited | capture_log `audit`: `user.added`, `user.updated` (role and is_active), `login`; `apps/accounts/views.py` |
| Audit trail is read through the API, not the app | no audit page in the web repo (grep); `AuditLogViewSet` read-only (api_probe `audit_post/patch/delete` 405) |

Real screens: scenes 2 to 5 use screenshots of the real front end on the real backend (capture.mjs). Drawn: title, problem, close, the check lists and callout boxes, the address strip, the "what the server answers" card and the audit card (text taken from real results).
