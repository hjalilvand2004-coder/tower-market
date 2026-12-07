"""تست پرداخت: idempotency callback تکراری، انقضا و آزادسازی رزرو، بازپرداخت."""
from tests.conftest import auth, login


def _create_order(client, world, key, offer_id=None, qty=1, seller_key="profile2_id"):
    token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": key},
                    json={"items": [{"offer_id": offer_id or world["offer2_id"], "qty": qty}],
                          "deliveries": [{"seller_profile_id": world[seller_key],
                                          "method": "door"}]})
    assert r.status_code == 200, r.text
    return token, r.json()


def _make_offer(world, *, stock: int = 5, price: int = 1_000_000) -> int:
    """ساخت عرضهٔ اختصاصی برای هر تست (مستقل از وضعیت سایر تست‌ها)."""
    from app.core.db import SessionLocal
    from app.models import (Category, InventoryBalance, Market, Offer, OfferStatus, Product,
                            SellerProfile, SupplySource, User)
    db = SessionLocal()
    try:
        market = db.get(Market, world["market_id"])
        seller_user_id = db.query(User).join(
            SellerProfile, SellerProfile.user_id == User.id).filter(
            SellerProfile.id == world["profile1_id"]).first().id
        cat = db.get(Category, world["category_id"])
        product = Product(market_id=market.id, category_id=cat.id,
                          title="کالای اختصاصی تست", source="local",
                          created_by_id=seller_user_id)
        db.add(product)
        db.flush()
        offer = Offer(market_id=market.id, seller_profile_id=world["profile1_id"],
                      product_id=product.id, status=OfferStatus.active,
                      price_rials=price, min_order_qty=1,
                      supply_source=SupplySource.seller_own,
                      delivery_methods=["door"], delivery_fee_rials=100_000)
        db.add(offer)
        db.flush()
        db.add(InventoryBalance(offer_id=offer.id, market_id=market.id,
                                on_hand=stock, reserved=0))
        db.commit()
        return offer.id
    finally:
        db.close()


def _pay(client, token, order):
    payment_id = order["payment"]["id"]
    return client.post(f"/api/v1/payments/{payment_id}/verify",
                       headers=auth(token), json={})


def test_verify_and_duplicate_callback(client, world):
    """پرداخت موفق + callback تکراری → بدون رکورد مالی تکراری."""
    token, order = _create_order(client, world, "pay-1")
    r = _pay(client, token, order)
    assert r.status_code == 200
    assert r.json()["status"] == "success"
    assert r.json()["order_status"] == "paid"

    r2 = _pay(client, token, order)
    assert r2.status_code == 200
    assert r2.json()["status"] == "already_processed"

    # تعداد پرداخت‌های موفق این سفارش = ۱ (callback تکراری رکورد جدید نساخته)
    from app.core.db import SessionLocal
    from app.models import Payment, PaymentStatus
    db = SessionLocal()
    try:
        cnt = db.query(Payment).filter(
            Payment.order_id == order["id"],
            Payment.status == PaymentStatus.success).count()
        assert cnt == 1
        p = db.query(Payment).filter(Payment.order_id == order["id"]).first()
        assert p.callback_count >= 2  # فراخوانی تکراری شمرده شده
    finally:
        db.close()


def test_failed_simulation_then_paid(client, world):
    token, order = _create_order(client, world, "pay-2")
    payment_id = order["payment"]["id"]
    r = client.post(f"/api/v1/payments/{payment_id}/verify",
                    headers=auth(token), json={"simulate": "fail"})
    assert r.status_code == 409
    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    assert r.json()["status"] == "pending_payment"  # سفارش دست‌نخورده تا مهلت


def test_expiry_releases_reservation(client, world):
    """سفارش پرداخت‌نشده پس از مهلت منقضی می‌شود و رزرو آزاد می‌گردد."""
    offer_id = _make_offer(world, stock=2, price=300_000)

    token, order = _create_order(client, world, "pay-3", offer_id=offer_id,
                                 seller_key="profile1_id")

    from app.core.db import SessionLocal
    from app.models import InventoryBalance, Payment
    db = SessionLocal()
    try:
        bal = db.query(InventoryBalance).filter(InventoryBalance.offer_id == offer_id).first()
        before_reserved = bal.reserved
        assert before_reserved > 0
        # مهلت را به گذشته می‌بریم و job را اجرا می‌کنیم
        p = db.query(Payment).filter(Payment.order_id == order["id"]).first()
        from datetime import timedelta
        from app.core.security import now_utc
        p.expires_at = now_utc() - timedelta(minutes=1)
        db.commit()
        from app.services import order_service
        expired = order_service.expire_unpaid_orders(db)
        db.commit()
        assert expired >= 1
        db.expire_all()
        bal = db.query(InventoryBalance).filter(InventoryBalance.offer_id == offer_id).first()
        assert bal.reserved == before_reserved - 1
        p2 = db.query(Payment).filter(Payment.order_id == order["id"]).first()
        assert p2.status == "expired"
    finally:
        db.close()

    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    assert r.json()["status"] == "expired"


def test_seller_reject_creates_partial_refund(client, world):
    """رد فروشنده → بازپرداخت همان زیرسفارش؛ وضعیت پرداخت جدا از سفارش."""
    offer_id = _make_offer(world, stock=3)
    token, order = _create_order(client, world, "pay-4", offer_id=offer_id,
                                 seller_key="profile1_id")
    assert _pay(client, token, order).status_code == 200

    sub = order["seller_orders"][0]
    s_token = login(client, world["seller1_phone"])
    r = client.post(f"/api/v1/seller/orders/{sub['id']}/reject",
                    headers=auth(s_token), json={"reason": "ناموجود شد"})
    assert r.status_code == 200
    assert r.json()["status"] == "rejected"

    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    order_after = r.json()
    assert order_after["payment"]["status"] == "refunded"  # تنها زیرسفارش همین بود
    assert order_after["status"] == "cancelled"

    from app.core.db import SessionLocal
    from app.models import Refund, RefundStatus
    db = SessionLocal()
    try:
        refunds = db.query(Refund).filter(Refund.seller_order_id == sub["id"]).all()
        assert len(refunds) == 1
        assert refunds[0].status == "refunded"
        assert refunds[0].amount_rials == sub["total_rials"]
    finally:
        db.close()
