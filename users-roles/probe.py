"""Evidence probe: runs the REAL backend's API (Django test client, throwaway Postgres database, fictional data) through
the users / roles / permissions edge cases the tutorial must not get wrong, and writes what the backend actually answered.
usage (from the mega-net-erp-cloud checkout, DATABASE_URL pointing at a throwaway DB):
    PROBE_OUT=/path/evidence/api_probe.json REGISTRATION_ENABLED=true python3 manage.py shell < probe.py
Nothing here is shown on screen; it backs the claims the video makes and the risks listed in the report."""
import json, os, secrets
from rest_framework.test import APIClient
from apps.accounts.models import User, Role, Membership
from rest_framework.authtoken.models import Token

PW = "Aa1!" + secrets.token_urlsafe(18)
def client(tok=None):
    c = APIClient(HTTP_HOST="localhost")
    if tok: c.credentials(HTTP_AUTHORIZATION=f"Token {tok}")
    return c
def body(r):
    try: return json.loads(json.dumps(r.data, default=str))
    except Exception: return r.content.decode()[:300]
LOG = {}
def rec(key, r):
    d = body(r)
    LOG[key] = {"status": r.status_code, "body": (d if r.status_code >= 400 or key.startswith("keep_") else "ok")}; return r
def ok(r): assert r.status_code in (200, 201, 204), (r.status_code, body(r)); return r

reg = ok(client().post("/api/v1/auth/register/", {"organization_name": "Probe Trading", "email": "owner@probe.example", "password": PW, "first_name": "Sample", "last_name": "Owner"}, format="json"))
owner = client(reg.data["token"])
rl = {r["name"]: r for r in owner.get("/api/v1/roles/").data["results"]}
roles = {n: r["id"] for n, r in rl.items()}
LOG["role_names_available"] = list(rl)
LOG["role_flags_true"] = {n: sorted(k[4:] for k, v in r.items() if k.startswith("can_") and v) for n, r in rl.items()}
LOG["role_flag_count"] = len([k for k in rl["owner"] if k.startswith("can_")])
rec("roles_post_create_custom", owner.post("/api/v1/roles/", {"name": "custom"}, format="json"))
rec("roles_patch", owner.patch(f"/api/v1/roles/{roles['staff']}/", {"can_manage_users": True}, format="json"))
LOG["login_role_choices"] = [c["name"] for c in client().get("/api/v1/auth/roles/").data]

def add(c, email, role, **kw):
    d = {"email": email, "password": PW, "role": roles[role], "first_name": "Sample", "last_name": role}; d.update(kw); return c.post("/api/v1/users/", d, format="json")
for e, r in [("admin@probe.example", "admin"), ("cashier@probe.example", "sales_staff"), ("staff@probe.example", "staff"), ("acct@probe.example", "accountant")]:
    ok(add(owner, e, r))
User.objects.filter(email__endswith="@probe.example").update(must_change_password=False)
def login(email, role, pw=None): return client().post("/api/v1/auth/login/", {"email": email, "password": pw or PW, "role": role}, format="json")
PW2 = "Tablechair"
tok = {}
for e, r in [("admin@probe.example", "admin"), ("cashier@probe.example", "sales_staff"), ("staff@probe.example", "staff"), ("acct@probe.example", "accountant")]:
    tok[r] = login(e, r).data["token"]
admin, cashier, staff, acct = client(tok["admin"]), client(tok["sales_staff"]), client(tok["staff"]), client(tok["accountant"])
mid = {m["email"]: m["id"] for m in owner.get("/api/v1/users/").data["results"]}
LOG["users_list_fields"] = sorted(owner.get("/api/v1/users/").data["results"][0].keys())

# 1. what a cashier-style role is refused (the server, not the menu)
for key, path in [("users", "/api/v1/users/"), ("business_settings", "/api/v1/business-settings/"), ("audit_logs", "/api/v1/audit-logs/"),
                  ("expenses", "/api/v1/expenses/"), ("bank_accounts", "/api/v1/bank-accounts/"), ("journal", "/api/v1/journal-entries/"), ("employees", "/api/v1/employees/")]:
    rec(f"cashier_get_{key}", cashier.get(path)); rec(f"staff_get_{key}", staff.get(path))
rec("cashier_get_sales", cashier.get("/api/v1/sales/")); rec("cashier_get_customers", cashier.get("/api/v1/customers/"))
rec("cashier_post_user", add(cashier, "x@probe.example", "staff"))

# 2. escalation attempts by an Admin
LOG["admin_can_manage_users"] = rl["admin"]["can_manage_users"]
rec("admin_creates_owner", add(admin, "owner2@probe.example", "owner"))
rec("admin_creates_admin", add(admin, "admin2@probe.example", "admin"))
rec("admin_promotes_cashier_to_owner", admin.patch(f"/api/v1/users/{mid['cashier@probe.example']}/", {"role": roles["owner"]}, format="json"))
rec("admin_changes_own_role", admin.patch(f"/api/v1/users/{mid['admin@probe.example']}/", {"role": roles["owner"]}, format="json"))
rec("admin_deactivates_owner", admin.patch(f"/api/v1/users/{mid['owner@probe.example']}/", {"is_active": False}, format="json"))
rec("admin_demotes_owner", admin.patch(f"/api/v1/users/{mid['owner@probe.example']}/", {"role": roles["admin"]}, format="json"))
rec("admin_resets_owner_password", admin.post(f"/api/v1/users/{mid['owner@probe.example']}/reset-password/"))
rec("admin_deletes_owner", admin.delete(f"/api/v1/users/{mid['owner@probe.example']}/"))
rec("admin_deactivates_self", admin.patch(f"/api/v1/users/{mid['admin@probe.example']}/", {"is_active": False}, format="json"))
rec("owner_deactivates_self", owner.patch(f"/api/v1/users/{mid['owner@probe.example']}/", {"is_active": False}, format="json"))
rec("owner_demotes_self", owner.patch(f"/api/v1/users/{mid['owner@probe.example']}/", {"role": roles["admin"]}, format="json"))
rec("owner_deletes_self", owner.delete(f"/api/v1/users/{mid['owner@probe.example']}/"))
LOG["owners_after_attempts"] = Membership.objects.filter(role__name="owner", is_active=True, organization__name="Probe Trading").count()
# an Owner may make a second Owner through the API (the web form does not offer the Owner role)
r = rec("keep_owner_creates_second_owner", add(owner, "owner2@probe.example", "owner")); User.objects.filter(email="owner2@probe.example").update(must_change_password=False)
LOG["web_form_offers_owner_role"] = False  # see web src/lib/roles.ts ASSIGNABLE_ROLE_NAMES (checked by reading the code)
# 3. last Owner: second owner demotes the first, then the second is the only one left
o2 = client(login("owner2@probe.example", "owner").data["token"])
rec("keep_owner2_demotes_owner1", o2.patch(f"/api/v1/users/{mid['owner@probe.example']}/", {"role": roles["admin"]}, format="json"))
rec("owner2_deactivates_self_last_owner", o2.patch(f"/api/v1/users/{ [m for m in o2.get('/api/v1/users/').data['results'] if m['email']=='owner2@probe.example'][0]['id'] }/", {"is_active": False}, format="json"))
LOG["owners_after_demote"] = Membership.objects.filter(role__name="owner", is_active=True, organization__name="Probe Trading").count()
# the previously demoted owner (now an Admin) tries to take ownership back
a1 = client(login("owner@probe.example", "admin").data["token"])
rec("demoted_owner_repromotes_self", a1.patch(f"/api/v1/users/{mid['owner@probe.example']}/", {"role": roles["owner"]}, format="json"))
# put owner1 back as Owner so the rest of the probe keeps using `owner`
rec("keep_owner2_restores_owner1", o2.patch(f"/api/v1/users/{mid['owner@probe.example']}/", {"role": roles["owner"]}, format="json"))

# 4. password rules (API response to weak passwords when the owner creates a user)
for key, pw in [("short", "Ab1!xyz"), ("common", "password123"), ("numeric_only", "1827364509"), ("similar_to_email", "newhire.sample@probe.example")]:
    rec(f"password_{key}", owner.post("/api/v1/users/", {"email": "newhire.sample@probe.example", "password": pw, "role": roles["staff"]}, format="json"))
r = rec("keep_password_10_chars_no_symbol", owner.post("/api/v1/users/", {"email": "weakish@probe.example", "password": "Tablechair", "role": roles["staff"]}, format="json"))
LOG["password_validators"] = ["UserAttributeSimilarity", "MinimumLength(10)", "CommonPassword", "NumericPassword"]
# the person must change the password the admin chose
print(LOG["keep_password_10_chars_no_symbol"]); newu = login("weakish@probe.example", "staff", PW2); rec("keep_new_user_must_change_flag", newu)
LOG["new_user_login_must_change_password"] = newu.data["user"]["must_change_password"]
ntok = client(newu.data["token"]); rec("keep_new_user_gets_blocked", ntok.get("/api/v1/sales/")); rec("keep_new_user_me_ok", ntok.get("/api/v1/auth/me/"))

# 5. role change for a user who is already signed in
LOG["cashier_expenses_before"] = cashier.get("/api/v1/expenses/").status_code
rec("keep_role_change_cashier_to_accountant", owner.patch(f"/api/v1/users/{mid['cashier@probe.example']}/", {"role": roles["accountant"]}, format="json"))
LOG["cashier_old_token_expenses_after_role_change"] = cashier.get("/api/v1/expenses/").status_code
LOG["cashier_old_token_me_role_after_change"] = cashier.get("/api/v1/auth/me/").data.get("role")
LOG["cashier_old_token_sales_after_change"] = cashier.get("/api/v1/sales/").status_code
rec("keep_role_change_back", owner.patch(f"/api/v1/users/{mid['cashier@probe.example']}/", {"role": roles["sales_staff"]}, format="json"))
LOG["cashier_old_token_after_change_back_sales"] = cashier.get("/api/v1/sales/").status_code

# 6. deactivate a signed-in user: does the old token still work?
rec("keep_deactivate_cashier", owner.patch(f"/api/v1/users/{mid['cashier@probe.example']}/", {"is_active": False}, format="json"))
LOG["deactivated_token_token_row_exists"] = Token.objects.filter(key=tok["sales_staff"]).exists()
for key, path in [("me", "/api/v1/auth/me/"), ("sales", "/api/v1/sales/"), ("dashboard", "/api/v1/dashboard/overview/"), ("receipts", "/api/v1/receipts/"), ("announcements", "/api/v1/announcements/")]:
    rec(f"deactivated_token_get_{key}", cashier.get(path))
rec("deactivated_login_again", login("cashier@probe.example", "sales_staff"))
rec("deactivated_logout", cashier.post("/api/v1/auth/logout/"))
LOG["deactivated_token_row_after_logout_attempt"] = Token.objects.filter(key=tok["sales_staff"]).exists()
rec("keep_reactivate_cashier", owner.patch(f"/api/v1/users/{mid['cashier@probe.example']}/", {"is_active": True}, format="json"))
LOG["reactivated_old_token_sales"] = client(tok["sales_staff"]).get("/api/v1/sales/").status_code
# the user account itself (User.is_active) is never changed by Deactivate
LOG["user_row_is_active_after_deactivate"] = User.objects.get(email="cashier@probe.example").is_active

# 7. delete, reset password
rec("keep_reset_password_staff", owner.post(f"/api/v1/users/{mid['staff@probe.example']}/reset-password/"))
LOG["reset_password_response_keys"] = sorted(LOG["keep_reset_password_staff"]["body"].keys()) if isinstance(LOG["keep_reset_password_staff"]["body"], dict) else None
LOG["reset_password_old_token_after"] = staff.get("/api/v1/auth/me/").status_code
rec("keep_delete_acct_user", owner.delete(f"/api/v1/users/{mid['acct@probe.example']}/"))
LOG["deleted_user_row_remains"] = User.objects.filter(email="acct@probe.example").exists()
LOG["deleted_user_old_token_me"] = acct.get("/api/v1/auth/me/").status_code
LOG["user_cap"] = "none found in code (grep)"

# 8. audit trail
LOG["audit_actions"] = [f"{e['action']} | {e.get('actor_email')} | {json.dumps(e.get('metadata'), sort_keys=True)}" for e in reversed(owner.get("/api/v1/audit-logs/?page_size=200").data["results"])]
rec("audit_delete", owner.delete(f"/api/v1/audit-logs/{owner.get('/api/v1/audit-logs/').data['results'][0]['id']}/"))
rec("audit_patch", owner.patch(f"/api/v1/audit-logs/{owner.get('/api/v1/audit-logs/').data['results'][0]['id']}/", {"action": "x"}, format="json"))
rec("audit_post", owner.post("/api/v1/audit-logs/", {"action": "x"}, format="json"))
rec("admin_get_audit", admin.get("/api/v1/audit-logs/"))
import re
open(os.environ["PROBE_OUT"], "w").write(re.sub(r'("(?:token|temporary_password)": )"[^"]*"', r'\1"[redacted]"', json.dumps(LOG, indent=1, default=str))); print("probe written")
