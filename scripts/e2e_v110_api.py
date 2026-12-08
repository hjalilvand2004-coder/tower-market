#!/usr/bin/env python3
"""e2e زندهٔ نسخهٔ ۱٫۱۰ — کیف پول روی سرور کامل 8076: شارژ، پرداخت نقدی/اعتباری، بازپرداخت."""
import json
import urllib.request
from urllib.parse import quote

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
    _, r1 = call("POST", "/auth/otp/request", {"phone": phone})
    _, r2 = call("POST", "/auth/otp/verify", {"phone": phone, "code": r1["dev_code"]})
    return r2["access_token"]


admin = login("09120000001")
buyer = login("09120000003")
_, mem = call("GET", "/me/memberships", token=buyer)
mid = [m for m in mem["items"] if m["status"] == "active"][0]["market_id"]

# ۱. کیف پول دمو (seed): موجودی و سقف اعتبار از پیش تنظیم است
s, w = call("GET", f"/markets/{mid}/me/wallet", token=buyer)
wal = w["wallet"]
print(f"[1] wallet {s} — balance={wal['balance_rials']:,} limit={wal['credit_limit_rials']:,} "
      f"used={wal['credit_used_rials']:,} available={wal['credit_available_rials']:,}")

# ۲. شارژ + ایدمپوتنت
s, t = call("POST", f"/markets/{mid}/me/wallet/topup", {"amount_rials": 300_000}, token=buyer)
s, v1 = call("POST", f"/markets/{mid}/me/wallet/topup/{t['id']}/verify", {"simulate": "success"},
             token=buyer, idem=f"e2e-topup-{t['id']}")
s, v2 = call("POST", f"/markets/{mid}/me/wallet/topup/{t['id']}/verify", {"simulate": "success"}, token=buyer)
print(f"[2] topup {s} — new_balance={v1['balance_rials']:,} | repeat: {v2['status']} (انتظار already_processed)")

# ۲٫۵. پذیرش منشور فعال (پیش‌نیاز ثبت سفارش)
s, st = call("GET", f"/markets/{mid}/policies/status", token=buyer)
missing = st.get("missing", [])
if missing:
    call("POST", f"/markets/{mid}/policies/accept",
         {"version_ids": [m["policy_version_id"] for m in missing]}, token=buyer)
    print("[2.5] policies accepted ✓")

# ۲٫۶. شارژ بزرگ برای پوشش سفارش گران دمو
s, t2 = call("POST", f"/markets/{mid}/me/wallet/topup", {"amount_rials": 10_000_000}, token=buyer)
call("POST", f"/markets/{mid}/me/wallet/topup/{t2['id']}/verify", {"simulate": "success"},
     token=buyer, idem=f"e2e-topup2-{t2['id']}")

# ۳. سفارش از عرضهٔ فروشندهٔ دمو و پرداخت کامل از موجودی
import sqlite3
con = sqlite3.connect("/tmp/tm_e2e110.db")
row = con.execute("SELECT id, seller_profile_id FROM offers WHERE status='active' LIMIT 1").fetchone()
con.close()
offer_id, profile_id = row
s, order = call("POST", f"/markets/{mid}/checkout",
                {"items": [{"offer_id": offer_id, "qty": 1}],
                 "deliveries": [{"seller_profile_id": profile_id, "method": "door"}]},
                token=buyer, idem=f"e2e-wallet-order-{offer_id}")
total = order["total_rials"]
s, paid = call("POST", f"/markets/{mid}/orders/{order['id']}/pay-with-wallet", {},
               token=buyer, idem=f"e2e-walletpay-{order['id']}")
print(f"[3] wallet-pay {s} — total={total:,} used_balance={paid['used_balance_rials']:,} "
      f"used_credit={paid['used_credit_rials']:,} order={paid['order_status']}")
s, again = call("POST", f"/markets/{mid}/orders/{order['id']}/pay-with-wallet", {}, token=buyer)
print(f"[3b] re-pay {s} (انتظار 409)")

# ۴. بازپرداخت اعتبار
s, w2 = call("GET", f"/markets/{mid}/me/wallet", token=buyer)
if w2["wallet"]["credit_used_rials"] > 0 and w2["wallet"]["balance_rials"] > 0:
    s, rp = call("POST", f"/markets/{mid}/me/wallet/repay",
                 {"amount_rials": min(w2["wallet"]["credit_used_rials"], w2["wallet"]["balance_rials"])},
                 token=buyer)
    print(f"[4] repay {s} — credit_used={rp['credit_used_rials']:,} balance={rp['balance_rials']:,}")
else:
    print("[4] repay — اعتبار مصرف‌شده برای بازپرداخت نیست (طبیعی برای دمو)")

# ۵. تراکنش‌ها + SPA + مسیرهای جدید
s, txs = call("GET", f"/markets/{mid}/me/wallet/transactions", token=buyer)
print(f"[5] transactions {s} — {len(txs['items'])} رکورد")
req = urllib.request.Request("http://127.0.0.1:8076/wallet")
code = urllib.request.urlopen(req).status
print(f"[6] SPA /wallet -> {code}")

print("\nE2E v1.10 DONE ✓")
