#!/usr/bin/env python3
"""e2e زندهٔ نسخهٔ ۱٫۱۱ — شارژ ماهانه و مالی برج روی سرور کامل 8076."""
import json
import sqlite3
import urllib.request

BASE = "http://127.0.0.1:8076/api/v1"
DB = "/tmp/tm_e2e111.db"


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
    _, r1 = call("POST", "/auth/otp/request", {"phone": phone})
    _, r2 = call("POST", "/auth/otp/verify", {"phone": phone, "code": r1["dev_code"]})
    return r2["access_token"]


admin = login("09120000001")
buyer = login("09120000003")
_, mem = call("GET", "/me/memberships", token=buyer)
mid = [m for m in mem["items"] if m["status"] == "active"][0]["market_id"]

# ۱. شارژهای من (seed: دو دوره، برخی پرداخت‌شده)
s, mine = call("GET", f"/markets/{mid}/me/charges", token=buyer)
unpaid = [a for a in mine["assessments"] if a["status"] == "unpaid"]
print(f"[1] me/charges {s} — assessments={len(mine['assessments'])} unpaid={len(unpaid)} "
      f"debt={mine['total_debt_rials']:,} credit={mine['total_credit_rials']:,} period={mine['period_label_fa']}")

# ۲. پرداخت باقی‌ماندهٔ قبض پرداخت‌نشده از کیف پول (بعد از شارژ کیف پول)
s, w = call("GET", f"/markets/{mid}/me/wallet", token=buyer)
need = sum(a["remaining_rials"] for a in unpaid)
if w["wallet"]["balance_rials"] < need:
    s, t = call("POST", f"/markets/{mid}/me/wallet/topup", {"amount_rials": need + 1_000_000}, token=buyer)
    call("POST", f"/markets/{mid}/me/wallet/topup/{t['id']}/verify", {"simulate": "success"},
         token=buyer, idem=f"e2e111-topup-{t['id']}")
if unpaid:
    a = unpaid[0]
    s, pay = call("POST", f"/markets/{mid}/me/charges/{a['id']}/pay",
                  {"method": "wallet"}, token=buyer, idem=f"e2e111-charg-pay-{a['id']}")
    print(f"[2] wallet-pay charge {s} — paid={pay['paid_rials']:,} status={pay['assessment_status']} "
          f"remaining={pay['remaining_rials']:,}")
    s, again = call("POST", f"/markets/{mid}/me/charges/{a['id']}/pay", {"method": "wallet"}, token=buyer)
    print(f"[2b] double-pay {s} (انتظار 409)")

# ۳. مدیر: تعرفه‌ها + تولید ایدمپوتنت + گزارش روند
s, tariffs = call("GET", f"/markets/{mid}/admin/charge-tariffs", token=admin)
s, gen = call("POST", f"/markets/{mid}/admin/charges/generate", {}, token=admin, idem="e2e111-gen")
s, rep = call("GET", f"/markets/{mid}/admin/charges/report", token=admin)
print(f"[3] tariffs={len(tariffs['items'])} | generate {s}: created={gen['created']} "
      f"skipped={gen['skipped_existing']} | trend_periods={len(rep['trend'])} "
      f"rate={rep['totals']['collection_rate']}% delinquents={len(rep['delinquents'])}")

# ۴. مالی: سرفصل‌ها + سند جدید + گزارش
s, accs = call("GET", f"/markets/{mid}/finance/accounts", token=admin)
s, ent = call("POST", f"/markets/{mid}/finance/entries",
              {"account_id": accs["items"][0]["id"], "amount_rials": 750_000,
               "title": "خرید لامپ بخش مشاع e2e", "occurred_at": "2026-12-08",
               "method": "cash", "receipt_no": "E2E-111"}, token=admin)
s, frep = call("GET", f"/markets/{mid}/finance/report", token=admin)
print(f"[4] accounts={len(accs['items'])} | entry {s} +{ent['amount_rials']:,} period={ent['period_label']} | "
      f"fund={frep['fund_balance_rials']:,} unit_balances={len(frep['unit_balances'])}")

# ۵. تراز یک واحد از دید ساکن + SPA مسیرهای جدید
con = sqlite3.connect(DB)
print("[5] payments:", con.execute("SELECT method, amount_rials FROM charge_payments").fetchall())
con.close()
for path in ("/my-charges", "/charges-admin", "/finance"):
    code = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:8076{path}")).status
    print(f"[6] SPA {path} -> {code}")

print("\nE2E v1.11 DONE ✓")
