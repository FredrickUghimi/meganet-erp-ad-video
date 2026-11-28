"""Drives the REAL Mega-Net ERP Cloud API (Django test client, throwaway Postgres database 'audit_demo')
to create a fictional business and a spread of audited actions, then saves what the real
/audit-logs/ endpoint returns (owner), what a Staff user gets (403), and what write attempts get (405).
usage (from the mega-net-erp-cloud checkout, env DATABASE_URL pointing at the throwaway DB):
    python3 manage.py shell < seed_demo.py     -> writes audit-trail/screens/api_evidence.json"""
import json, os
from rest_framework.test import APIClient
from apps.audit.models import AuditLog

OUT = os.environ["EVIDENCE_OUT"]
import secrets
PW = "Aa1!" + secrets.token_urlsafe(18)  # random throwaway password, never stored
def client(tok=None):
    c = APIClient(HTTP_HOST="localhost")
    if tok: c.credentials(HTTP_AUTHORIZATION=f"Token {tok}")
    return c
def ok(r, *codes):
    assert r.status_code in (codes or (200, 201)), (r.status_code, getattr(r, "data", r.content))
    return r

anon = client()
reg = ok(anon.post("/api/v1/auth/register/", {"organization_name": "Demo Trading Co.", "email": "owner@demo.example", "password": PW,
        "first_name": "Sample", "last_name": "Owner"}, format="json"))
owner = client(reg.data["token"])
roles = {r["name"]: r["id"] for r in owner.get("/api/v1/roles/").data["results"]}
ok(owner.post("/api/v1/users/", {"email": "sample.user.a@demo.example", "password": PW, "role": roles["staff"], "first_name": "Sample", "last_name": "User A"}, format="json"))
ok(owner.post("/api/v1/users/", {"email": "sample.user.b@demo.example", "password": PW, "role": roles["sales_staff"], "first_name": "Sample", "last_name": "User B"}, format="json"))
members = {m["email"] if "email" in m else m["user"]["email"]: m for m in owner.get("/api/v1/users/").data["results"]}
mid = members["sample.user.b@demo.example"]["id"]
# Users added by an Owner must change their password at first sign-in; clear that flag on the demo
# account so the Staff request below is refused for its ROLE (the thing being shown), not for that.
from apps.accounts.models import User
User.objects.filter(email__endswith="@demo.example").update(must_change_password=False)
client().post("/api/v1/auth/login/", {"email": "sample.user.a@demo.example", "password": "wrong-password", "role": "staff"}, format="json")
staff_tok = client().post("/api/v1/auth/login/", {"email": "sample.user.a@demo.example", "password": PW, "role": "staff"}, format="json").data["token"]
staff = client(staff_tok)
# settings change
ok(owner.patch("/api/v1/business-settings/", {"business_name": "Demo Trading Company", "phone_number": "0800 000 0000"}, format="json"))
# role change
ok(owner.patch(f"/api/v1/users/{mid}/", {"role": roles["accountant"]}, format="json"))
# customer, edited
cust = ok(owner.post("/api/v1/customers/", {"name": "Sample Customer A Ltd", "email": "a@customer.example"}, format="json"))
ok(owner.patch(f"/api/v1/customers/{cust.data['id']}/", {"name": "Sample Customer A Limited"}, format="json"))
# payroll: employee + pay setup (amounts must stay out of the trail)
emp = ok(owner.post("/api/v1/employees/", {"first_name": "Sample", "last_name": "Employee C", "start_date": "2026-01-05", "status": "active"}, format="json"))
ok(owner.put(f"/api/v1/pay-setups/{emp.data['id']}/", {"basic_salary": "412345.67"}, format="json"))

# a before/after change in payroll rules, and the one setting whose from/to is recorded
rs = owner.get("/api/v1/payroll-rules/").data["results"][0]
ok(owner.patch(f"/api/v1/payroll-rules/{rs['id']}/", {"employee_pension_percent": "10"}, format="json"))
ok(owner.patch("/api/v1/business-settings/", {"time_owner_self_approval": True}, format="json"))
# Spread the demo events over four days (direct write to the THROWAWAY demo database, so the list
# looks like a real week; the app itself offers no way to do this).
import datetime as dt
base = dt.datetime(2026, 11, 24, 8, 40, tzinfo=dt.timezone.utc)
offs = [0, 6, 9, 70, 75, 1440+95, 1440+130, 2880+55, 2880+200, 2880+215, 4320+30, 4320+52, 4320+70, 4320+95]
for e, m in zip(AuditLog.all_objects.order_by("id"), offs):
    AuditLog.all_objects.filter(pk=e.pk).update(created_at=base + dt.timedelta(minutes=m))
listing = owner.get("/api/v1/audit-logs/")
ok(listing)
first = listing.data["results"][-1]
ev = {
  "owner_list_status": listing.status_code, "owner_list": listing.json(),
  "owner_detail": owner.get(f"/api/v1/audit-logs/{first['id']}/").json(),
  "staff_list_status": staff.get("/api/v1/audit-logs/").status_code, "staff_list_body": staff.get("/api/v1/audit-logs/").json(),
  "anon_list_status": client().get("/api/v1/audit-logs/").status_code,
  "owner_post": [owner.post("/api/v1/audit-logs/", {"action": "forged"}, format="json").status_code],
  "owner_patch": [owner.patch(f"/api/v1/audit-logs/{first['id']}/", {"action": "x"}, format="json").status_code],
  "owner_put": [owner.put(f"/api/v1/audit-logs/{first['id']}/", {"action": "x"}, format="json").status_code],
  "owner_delete": [owner.delete(f"/api/v1/audit-logs/{first['id']}/").status_code],
  "query_filter_test": {"action_filter_len": len(owner.get("/api/v1/audit-logs/?action=login").json()["results"]), "total": listing.data["count"],
                        "search_len": len(owner.get("/api/v1/audit-logs/?search=settings").json()["results"])},
  "salary_in_trail": any("412345" in json.dumps(e["metadata"]) for e in listing.data["results"]),
}
ev["after_attempts_count"] = owner.get("/api/v1/audit-logs/").data["count"]
json.dump(ev, open(OUT, "w"), indent=1)
print("events:", listing.data["count"], "| staff:", ev["staff_list_status"], "| write attempts:", ev["owner_post"], ev["owner_patch"], ev["owner_put"], ev["owner_delete"], "| filters:", ev["query_filter_test"], "| salary leaked:", ev["salary_in_trail"])
