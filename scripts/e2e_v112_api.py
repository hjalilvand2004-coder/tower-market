#!/usr/bin/env python3
"""e2e زندهٔ نسخهٔ ۱٫۱۲ — لاگ احراز، مدیریت کاربران ابرمدیر، اسم مستعار، نقش حسابدار، ویجت/ریفرش."""
import json
import urllib.request

BASE = "http://127.0.0.1:8076/api/v1"


def call(method, path, body=None, token=None, idem=None):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if idem:
        req.add_header("Idempotency-Key", idem)
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}


def login(phone):
    import time
    r1 = {}
    for _ in range(10):  # محدودیت نرخ OTP → با انتظار دوباره می‌خواهیم
        _, r1 = call("POST", "/auth/otp/request", {"phone": phone})
        if "dev_code" in r1:
            break
        time.sleep(4)
    body = {"phone": phone, "code": r1["dev_code"]}
    _, r2 = call("POST", "/auth/otp/verify", body)
    if "admin_pin_required" in (r2.get("error") or {}).get("code", ""):
        time.sleep(1)
        for _ in range(10):  # کد قبلی مصرف شده — کد تازه
            _, r1 = call("POST", "/auth/otp/request", {"phone": phone})
            if "dev_code" in r1:
                break
            time.sleep(4)
        _, r2 = call("POST", "/auth/otp/verify",
                     {"phone": phone, "code": r1["dev_code"], "admin_pin": "123456"})
    return r2["access_token"]


superadmin = login("09120000000")   # ابرمدیر دمو
admin = login("09120000001")
buyer = login("09120000003")
_, mem = call("GET", "/me/memberships", token=buyer)
mid = [m for m in mem["items"] if m["status"] == "active"][0]["market_id"]

# ۱. لاگ احراز — ورودهای همین لحظه ثبت شده‌اند
s, logs = call("GET", "/admin/auth-logs", token=superadmin)
actions = {i["action"] for i in logs["items"]}
print(f"[1] auth-logs {s}: total={logs['total']} actions={sorted(actions)}")

# ۲. خروج ساکن → رویداد logout
s, _ = call("POST", "/auth/logout", {}, token=buyer)
s, logs = call("GET", "/admin/auth-logs?action=auth.logout", token=superadmin)
print(f"[2] logout event {s}: count={logs['total']}")

# ۳. کاربران ابرمدیر — آخرین ورود و نقش‌ها
s, users = call("GET", "/admin/users", token=superadmin)
u0 = users["items"][0]
print(f"[3] users {s}: total={users['total']} first={u0['phone']} roles={len(u0['roles'])} "
      f"logins={u0['login_count']} last={u0['last_login'][:16] if u0['last_login'] else None}")

# ۴. اسم مستعار — ساکن تعریف می‌کند و در پروفایلش می‌بیند
s, alias = call("PATCH", f"/markets/{mid}/me/alias", {"alias": "همسایهٔ شمالی واحد ۳"}, token=buyer)
print(f"[4] set-alias {s}: {alias.get('alias')} (قبلی: {alias.get('full_name')})")
s, dup = call("PATCH", f"/markets/{mid}/me/alias", {"alias": "همسایهٔ شمالی واحد ۳"}, token=login("09120000002"))
print(f"[4b] duplicate-alias {s} (انتظار 400)")

# ۵. نقش حسابدار — مدیر برج تخصیص می‌دهد به عضو دوم
_, mems = call("GET", "/me/memberships", token=login("09120000005"))
mem5 = next(m for m in mems["items"] if m["market_id"] == mid)
s, fr = call("POST", f"/markets/{mid}/admin/memberships/{mem5['id']}/finance-role",
             {"grant": True, "reason": "e2e: منصوب شدن به حسابداری برج"}, token=admin)
print(f"[5] finance-role grant {s}: granted={fr.get('granted')}")
tok5 = login("09120000005")
s, rep = call("GET", f"/markets/{mid}/finance/report", token=tok5)
print(f"[5b] accountant access finance report {s} (انتظار 200)")
s, _ = call("POST", f"/markets/{mid}/admin/memberships/{mem5['id']}/finance-role",
            {"grant": False, "reason": "e2e: پایان مأموریت"}, token=admin)
s, rep = call("GET", f"/markets/{mid}/finance/report", token=tok5)
print(f"[5c] after revoke {s} (انتظار 403)")

# ۶. SPA مسیرهای جدید + کش index.html
for path in ("/super-users", "/super-auth-logs", "/login", "/my-charges"):
    req = urllib.request.Request(f"http://127.0.0.1:8076{path}")
    resp = urllib.request.urlopen(req)
    cc = resp.headers.get("Cache-Control", "-")
    print(f"[6] SPA {path} -> {resp.status} | Cache-Control: {cc}")

print("\nE2E v1.12 DONE ✓")
