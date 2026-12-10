"""تست نسخهٔ ۱٫۱۲ — لاگ ورود/خروج، مدیریت کاربران ابرمدیر، اسم مستعار، نقش حسابدار."""
from tests.conftest import auth, login


def test_auth_login_and_logout_logged(client, world):
    """ورود موفق/ناموفق و خروج — همه در لاگ احراز ابرمدیر ثبت می‌شود."""
    buyer = login(client, world["buyer_phone"])

    # خروج → ثبت رویداد
    r = client.post("/api/v1/auth/logout", headers=auth(buyer), json={})
    assert r.status_code == 200 and r.json()["ok"] is True

    # تلاش ناموفق (کد غلط) → ثبت رویداد
    client.post("/api/v1/auth/otp/request", json={"phone": world["admin_phone"]})
    r = client.post("/api/v1/auth/otp/verify", json={"phone": world["admin_phone"], "code": "000000"})
    assert r.status_code in (400, 401)

    superadmin = login(client, world["super_phone"])
    r = client.get("/api/v1/admin/auth-logs", headers=auth(superadmin))
    assert r.status_code == 200, r.text
    actions = {i["action"] for i in r.json()["items"]}
    assert "auth.logout" in actions and "auth.login" in actions and "auth.login_failed" in actions

    # عضو عادی به لاگ دسترسی ندارد
    r = client.get("/api/v1/admin/auth-logs", headers=auth(buyer))
    assert r.status_code == 403


def test_superadmin_users_list_and_suspend(client, world):
    """ابرمدیر کاربران را می‌بیند (نقش‌ها/برج‌ها/آخرین ورود) و می‌تواند حساب را غیرفعال کند."""
    superadmin = login(client, world["super_phone"])
    H = auth(superadmin)
    r = client.get("/api/v1/admin/users", headers=H)
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert r.json()["total"] >= 1
    admin_row = next(u for u in items if u["phone"] == world["admin_phone"])
    assert any(ro["role"] == "market_admin" for ro in admin_row["roles"])
    # خریدار عضو فعال است و برج‌ها دیده می‌شوند
    buyer_row = next(u for u in items if u["phone"] == world["buyer_phone"])
    assert any(m["market_id"] == world["market_id"] for m in buyer_row["memberships"])

    # جست‌وجو با شماره
    r = client.get(f"/api/v1/admin/users?q={world['admin_phone']}", headers=H)
    assert all(world["admin_phone"] in u["phone"] for u in r.json()["items"])

    # غیرفعال‌سازی عضو عادی
    buyer = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/admin/users?q={world['buyer_phone']}", headers=H)
    uid = r.json()["items"][0]["id"]
    r = client.post(f"/api/v1/admin/users/{uid}/status", headers=H,
                    json={"is_active": False, "reason": "تست تعلیق حساب توسط ابرمدیر"})
    assert r.status_code == 200 and r.json()["is_active"] is False

    # ابرمدیر نمی‌تواند خودش را غیرفعال کند
    my = client.get(f"/api/v1/admin/users?q={world['super_phone']}", headers=H).json()["items"][0]["id"]
    r = client.post(f"/api/v1/admin/users/{my}/status", headers=H,
                    json={"is_active": False, "reason": "تست خودغیرفعال‌سازی"})
    assert r.status_code == 400

    # بازگردانی
    client.post(f"/api/v1/admin/users/{uid}/status", headers=H,
                json={"is_active": True, "reason": "پایان تعلیق آزمایشی"})


def test_member_alias_in_trade_flow(client, world):
    # world['profile1_id'] = پروفایل فروشندهٔ ۱ (همان فروشندهٔ آفر پیش‌فرض)
    """ساکن اسم مستعار تعریف می‌کند؛ در سفارش buyer_display همان نمایش داده می‌شود؛ یکتا است."""
    buyer = login(client, world["buyer_phone"])
    H = auth(buyer)
    mid = world["market_id"]

    r = client.patch(f"/api/v1/markets/{mid}/me/alias", headers=H,
                     json={"alias": "همسایهٔ طبقهٔ دوم"})
    assert r.status_code == 200 and r.json()["alias"] == "همسایهٔ طبقهٔ دوم", r.text

    # یکتایی — کاربر دیگر همان را نمی‌گیرد
    other = login(client, world["seller2_phone"])
    r = client.patch(f"/api/v1/markets/{mid}/me/alias", headers=auth(other),
                     json={"alias": "همسایهٔ طبقهٔ دوم"})
    assert r.status_code == 400

    # در سفارش بعدی خریدار با مستعار نمایش داده می‌شود
    offer = {"id": world["offer2_id"]}  # آفر فروشندهٔ ۲ — هم‌راستا با deliveries
    r = client.post(f"/api/v1/markets/{mid}/cart/items", headers=H,
                    json={"offer_id": offer["id"], "qty": 1})
    assert r.status_code == 200, r.text
    r = client.post(f"/api/v1/markets/{mid}/checkout",
                    headers={**H, "Idempotency-Key": "e2e-alias-order-1"},
                    json={"items": [{"offer_id": offer["id"], "qty": 1}],
                          "deliveries": [{"seller_profile_id": world["profile2_id"],
                                          "method": "door"}],
                          "buyer_note": "سفارش تست مستعار"})
    assert r.status_code == 200, r.text
    order = r.json()
    order_id = order["id"]
    r = client.post(f"/api/v1/payments/{order['payment']['id']}/verify", headers=H, json={})
    assert r.status_code == 200, r.text

    admin = login(client, world["admin_phone"])
    r = client.get(f"/api/v1/markets/{mid}/admin/orders", headers=auth(admin))
    o = next(x for x in r.json()["items"] if x["id"] == order_id)
    assert o["buyer_display"] == "همسایهٔ طبقهٔ دوم"

    # مدیر برج هم می‌تواند برای عضو مستعار تعیین کند
    r = client.get(f"/api/v1/me/memberships", headers=H)
    mem_id = next(m for m in r.json()["items"] if m["market_id"] == mid)["id"]
    r = client.post(f"/api/v1/markets/{mid}/admin/memberships/{mem_id}/alias",
                    headers=auth(admin), json={"alias": "مستعارِ تعیین‌شدهٔ مدیر"})
    assert r.status_code == 200, r.text


def test_finance_role_grant_and_revoke(client, world):
    """مدیر برج نقش حسابدار را به عضو می‌دهد و می‌گیرد؛ حسابدار به گزارش مالی می‌رسد."""
    admin = login(client, world["admin_phone"])
    mid = world["market_id"]
    buyer = login(client, world["buyer_phone"])
    mem_id = next(m["id"] for m in client.get("/api/v1/me/memberships",
                    headers=auth(buyer)).json()["items"] if m["market_id"] == mid)

    # عضو عادی حق تخصیص ندارد
    r = client.post(f"/api/v1/markets/{mid}/admin/memberships/{mem_id}/finance-role",
                    headers=auth(buyer), json={"grant": True, "reason": "تست غیرمجاز"})
    assert r.status_code == 403

    # مدیر برج تخصیص می‌دهد
    r = client.post(f"/api/v1/markets/{mid}/admin/memberships/{mem_id}/finance-role",
                    headers=auth(admin), json={"grant": True,
                                               "reason": "منصوب به‌عنوان مسئول مالی برج — مصوبهٔ مدیر"})
    assert r.status_code == 200 and r.json()["granted"] is True, r.text

    # حسابدار جدید به گزارش مالی دسترسی دارد
    r = client.get(f"/api/v1/markets/{mid}/finance/report", headers=auth(buyer))
    assert r.status_code == 200

    # تکرار تخصیص → مجدد فعال (بدون خطا)
    r = client.post(f"/api/v1/markets/{mid}/admin/memberships/{mem_id}/finance-role",
                    headers=auth(admin), json={"grant": True, "reason": "تمدید دسترسی مالی"})
    assert r.status_code == 200

    # سلب نقش
    r = client.post(f"/api/v1/markets/{mid}/admin/memberships/{mem_id}/finance-role",
                    headers=auth(admin), json={"grant": False, "reason": "پایان مأموریت حسابداری"})
    assert r.status_code == 200 and r.json()["granted"] is False
    r = client.get(f"/api/v1/markets/{mid}/finance/report", headers=auth(buyer))
    assert r.status_code == 403

    # سلب دوباره → تداخل
    r = client.post(f"/api/v1/markets/{mid}/admin/memberships/{mem_id}/finance-role",
                    headers=auth(admin), json={"grant": False, "reason": "سلب تکراری آزمایشی"})
    assert r.status_code == 409
