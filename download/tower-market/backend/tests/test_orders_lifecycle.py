"""تست چرخهٔ سفارش: پذیرش، آماده‌سازی، کد تحویل، تکمیل، لغو زیرسفارش، نظر."""
from tests.conftest import auth, login


def _full_order(client, world, key, offer_id=None):
    token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": key},
                    json={"items": [{"offer_id": offer_id or world["offer2_id"], "qty": 1}],
                          "deliveries": [{"seller_profile_id": world["profile2_id"],
                                          "method": "door"}]})
    assert r.status_code == 200, r.text
    order = r.json()
    payment_id = order["payment"]["id"]
    r = client.post(f"/api/v1/payments/{payment_id}/verify", headers=auth(token), json={})
    assert r.status_code == 200
    return token, order


def test_full_lifecycle_with_delivery_code(client, world):
    s_token = login(client, world["seller2_phone"])
    token, order = _full_order(client, world, "life-1")
    sub = order["seller_orders"][0]

    # اطلاعات تماس خریدار برای فروشنده فقط پس از پرداخت دیده می‌شود
    r = client.get(f"/api/v1/seller/orders?status=pending_accept", headers=auth(s_token))
    assert any(x["id"] == sub["id"] for x in r.json()["items"])
    assert r.json()["items"][0]["delivery"]["contact_phone"] is not None

    # پذیرش → آماده‌سازی → آماده
    r = client.post(f"/api/v1/seller/orders/{sub['id']}/accept", headers=auth(s_token), json={})
    assert r.status_code == 200 and r.json()["status"] == "accepted"
    r = client.post(f"/api/v1/seller/orders/{sub['id']}/preparing", headers=auth(s_token), json={})
    assert r.status_code == 200
    r = client.post(f"/api/v1/seller/orders/{sub['id']}/ready", headers=auth(s_token), json={})
    assert r.status_code == 200 and r.json()["status"] == "ready"

    # خریدار کد تحویل را می‌بیند
    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    code = r.json()["seller_orders"][0]["delivery"]["delivery_code"]
    assert code and len(code) == 6

    # کد اشتباه رد می‌شود
    r = client.post(f"/api/v1/seller/orders/{sub['id']}/deliver",
                    headers=auth(s_token), json={"code": "000000"})
    assert r.status_code == 409

    # کد درست → تحویل + تکمیل سفارش مادر
    r = client.post(f"/api/v1/seller/orders/{sub['id']}/deliver",
                    headers=auth(s_token), json={"code": code})
    assert r.status_code == 200
    assert r.json()["status"] == "delivered"

    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    assert r.json()["status"] == "completed"


def test_buyer_can_cancel_before_ready_and_get_refund(client, world):
    token, order = _full_order(client, world, "life-2")
    sub = order["seller_orders"][0]
    s_token = login(client, world["seller2_phone"])
    client.post(f"/api/v1/seller/orders/{sub['id']}/accept", headers=auth(s_token), json={})

    r = client.post(f"/api/v1/me/orders/{order['id']}/seller-orders/{sub['id']}/cancel",
                    headers=auth(token))
    assert r.status_code == 200
    data = r.json()
    sub_after = next(s for s in data["seller_orders"] if s["id"] == sub["id"])
    assert sub_after["status"] == "cancelled"
    assert data["payment"]["status"] == "refunded"


def test_review_after_delivery(client, world):
    s_token = login(client, world["seller2_phone"])
    token, order = _full_order(client, world, "life-3")
    sub = order["seller_orders"][0]
    client.post(f"/api/v1/seller/orders/{sub['id']}/accept", headers=auth(s_token), json={})
    client.post(f"/api/v1/seller/orders/{sub['id']}/ready", headers=auth(s_token), json={})
    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    code = r.json()["seller_orders"][0]["delivery"]["delivery_code"]
    client.post(f"/api/v1/seller/orders/{sub['id']}/deliver", headers=auth(s_token),
                json={"code": code})

    r = client.post(f"/api/v1/me/seller-orders/{sub['id']}/reviews",
                    headers=auth(token), json={"rating": 5, "text": "عالی بود"})
    assert r.status_code == 200
    # نظر تکراری ممنوع
    r = client.post(f"/api/v1/me/seller-orders/{sub['id']}/reviews",
                    headers=auth(token), json={"rating": 1})
    assert r.status_code == 409


def test_settlement_created_on_accept(client, world):
    token, order = _full_order(client, world, "life-4")
    sub = order["seller_orders"][0]
    s_token = login(client, world["seller2_phone"])
    client.post(f"/api/v1/seller/orders/{sub['id']}/accept", headers=auth(s_token), json={})

    r = client.get("/api/v1/seller/settlements?status=pending", headers=auth(s_token))
    st = next(x for x in r.json()["items"] if x["seller_order_id"] == sub["id"])
    assert st["gross_rials"] == sub["total_rials"]
    # کارمزد ۱۰٪ قوانین بازار تست
    assert st["commission_rials"] == round(sub["total_rials"] * 10 / 100)

    # تسویه توسط مدیر
    a_token = login(client, world["admin_phone"])
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/settlements/{st['id']}/settle",
        headers=auth(a_token))
    assert r.status_code == 200 and r.json()["status"] == "settled"
