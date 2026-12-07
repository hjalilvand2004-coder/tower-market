"""تست کنترل دسترسی: عضویت برج‌محور و جلوگیری از IDOR."""
from tests.conftest import auth, login


def test_unapproved_member_cannot_see_market(client, world):
    token = login(client, world["pending_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}", headers=auth(token))
    assert r.status_code == 403  # دانستن شناسهٔ بازار کافی نیست


def test_terminated_member_lost_access(client, world):
    token = login(client, world["terminated_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/offers", headers=auth(token))
    assert r.status_code == 403


def test_market_admin_of_other_market_cannot_manage(client, world):
    # فروشندهٔ برج تست، مدیرِ برج دیگر نیست
    token = login(client, world["seller1_phone"])
    r = client.get(f"/api/v1/markets/{world['market2_id']}/admin/dashboard", headers=auth(token))
    assert r.status_code == 403


def test_buyer_cannot_access_admin_endpoints(client, world):
    token = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/admin/dashboard", headers=auth(token))
    assert r.status_code == 403


def test_idor_order_returns_404(client, world):
    """سفارشِ خریدار دیگر با تغییر شناسه قابل دسترسی نیست."""
    # خریدار A سفارش می‌سازد
    a_token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(a_token), "Idempotency-Key": "idor-1"},
                    json={"items": [{"offer_id": world["offer1_id"], "qty": 1}],
                          "deliveries": [{"seller_profile_id": world["profile1_id"],
                                          "method": "door"}]})
    assert r.status_code == 200, r.text
    order_id = r.json()["id"]

    # خریدار B (کاربر جدید) تلاش برای دیدن سفارش A
    b_token = login(client, "09330000150")
    r = client.get(f"/api/v1/me/orders/{order_id}", headers=auth(b_token))
    assert r.status_code == 404

    r = client.post(f"/api/v1/me/orders/{order_id}/cancel", headers=auth(b_token))
    assert r.status_code == 404


def test_membership_request_and_approval_flow(client, world):
    # کاربر جدید درخواست عضویت می‌دهد
    token = login(client, "09330000160")
    r = client.post(f"/api/v1/markets/{world['market_id']}/membership-requests",
                    headers=auth(token),
                    json={"full_name": "ساکن تازه", "unit_number": "210"})
    assert r.status_code == 200
    assert r.json()["status"] == "pending"
    membership_id = r.json()["id"]

    # کاربر تأییدنشده هنوز دسترسی ندارد
    r = client.get(f"/api/v1/markets/{world['market_id']}", headers=auth(token))
    assert r.status_code == 403

    # مدیر برج تأیید می‌کند
    admin_token = login(client, world["admin_phone"], pin=None)
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/memberships/{membership_id}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 200, r.text

    # حالا دسترسی دارد
    r = client.get(f"/api/v1/markets/{world['market_id']}", headers=auth(token))
    assert r.status_code == 200
