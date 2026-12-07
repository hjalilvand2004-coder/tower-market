"""تست چک‌اوت، تقسیم چندفروشنده‌ای، snapshot قیمت و کنترل هم‌زمانی."""
import threading

from app.core.db import SessionLocal
from tests.conftest import auth, login


def test_multi_seller_order_split(client, world):
    """سبد چندفروشنده‌ای → یک سفارش مادر + زیرسفارش‌های مستقل + هزینهٔ تحویل جدا."""
    token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": "split-1"},
                    json={"items": [{"offer_id": world["offer1_id"], "qty": 1},
                                    {"offer_id": world["offer2_id"], "qty": 1}],
                          "deliveries": [
                              {"seller_profile_id": world["profile1_id"], "method": "door"},
                              {"seller_profile_id": world["profile2_id"], "method": "door"},
                          ]})
    assert r.status_code == 200, r.text
    order = r.json()
    assert order["status"] == "pending_payment"
    assert len(order["seller_orders"]) == 2
    subs = {s["seller"]["id"]: s for s in order["seller_orders"]}
    assert subs[world["profile1_id"]]["delivery_fee_rials"] == 100_000
    assert subs[world["profile2_id"]]["delivery_fee_rials"] == 200_000
    # snapshot قیمت اقلام
    assert all(item["unit_price_rials"] in (1_000_000, 2_000_000)
               for s in order["seller_orders"] for item in s["items"])


def test_price_change_does_not_alter_old_order(client, world):
    """تغییر قیمت عرضه، قیمت سفارش قبلی را تغییر نمی‌دهد."""
    token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": "snapshot-1"},
                    json={"items": [{"offer_id": world["offer1_id"], "qty": 1}],
                          "deliveries": [{"seller_profile_id": world["profile1_id"],
                                          "method": "door"}]})
    order_id = r.json()["id"]
    old_price = r.json()["seller_orders"][0]["items"][0]["unit_price_rials"]

    s_token = login(client, world["seller1_phone"])
    r = client.patch(f"/api/v1/markets/{world['market_id']}/seller/offers/{world['offer1_id']}",
                     headers=auth(s_token), json={"price_rials": 1_500_000})
    assert r.status_code == 200

    r = client.get(f"/api/v1/me/orders/{order_id}", headers=auth(token))
    assert r.json()["seller_orders"][0]["items"][0]["unit_price_rials"] == old_price


def test_insufficient_stock_rejected(client, world):
    """درخواست بیش از موجودی → خطای 409 و هیچ رزروی ثبت نمی‌شود."""
    token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": "over-1"},
                    json={"items": [{"offer_id": world["offer2_id"], "qty": 99}],
                          "deliveries": [{"seller_profile_id": world["profile2_id"],
                                          "method": "door"}]})
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "insufficient_stock"


def test_concurrent_checkout_never_oversells(client, world):
    """۱۰ خرید هم‌زمان روی موجودی ۵ — دقیقاً ۵ موفق (معیار پذیرش سند)."""
    # موجودی عرضهٔ ۱ را به ۵ می‌رسانیم
    from app.models import InventoryBalance
    db = SessionLocal()
    try:
        bal = db.query(InventoryBalance).filter(
            InventoryBalance.offer_id == world["offer1_id"]).first()
        bal.on_hand = 5
        bal.reserved = 0
        db.commit()
    finally:
        db.close()

    from app.core.config import get_settings
    from app.services import checkout_service
    from app.models import Market, User
    from app.core.errors import Conflict

    results = []
    lock = threading.Lock()

    def worker(i: int):
        db = SessionLocal()
        try:
            market = db.get(Market, world["market_id"])
            buyer = db.get(User, world["buyer_id"])
            checkout_service.checkout(
                db, market, buyer,
                items=[{"offer_id": world["offer1_id"], "qty": 1}],
                deliveries=[{"seller_profile_id": world["profile1_id"], "method": "door"}])
            db.commit()
            with lock:
                results.append("ok")
        except Conflict:
            db.rollback()
            with lock:
                results.append("conflict")
        except Exception as e:  # noqa: BLE001
            db.rollback()
            with lock:
                results.append(f"error:{e}")
        finally:
            db.close()

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)

    assert results.count("ok") == 5, results
    assert results.count("conflict") == 5, results

    # رزرو نهایی = ۵
    db = SessionLocal()
    try:
        bal = db.query(InventoryBalance).filter(
            InventoryBalance.offer_id == world["offer1_id"]).first()
        assert bal.reserved == 5
    finally:
        db.close()


def test_checkout_idempotency_key_replay(client, world):
    """همان Idempotency-Key → همان پاسخ، بدون سفارش دوم."""
    token = login(client, world["buyer_phone"])
    payload = {"items": [{"offer_id": world["offer2_id"], "qty": 1}],
               "deliveries": [{"seller_profile_id": world["profile2_id"], "method": "door"}]}
    r1 = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                     headers={**auth(token), "Idempotency-Key": "replay-1"}, json=payload)
    r2 = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                     headers={**auth(token), "Idempotency-Key": "replay-1"}, json=payload)
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]


def test_supply_chain_outage_is_not_fake_success(client, world):
    """قطعی تأمین → خطای شفاف؛ هرگز موفقیت کاذب ثبت نمی‌شود."""
    from app.core.db import SessionLocal
    from app.models import Offer, Product
    db = SessionLocal()
    try:
        offer = db.get(Offer, world["offer3_id"])
        p = db.get(Product, offer.product_id)
        p.external_product_id = "UNREACHABLE-TEST"
        db.commit()
    finally:
        db.close()

    token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": "outage-1"},
                    json={"items": [{"offer_id": world["offer3_id"], "qty": 1}],
                          "deliveries": [{"seller_profile_id": world["profile2_id"],
                                          "method": "door"}]})
    assert r.status_code == 503
    assert "تأمین" in r.json()["error"]["message"]

    # بازگرداندن شناسهٔ سالم برای بقیهٔ تست‌ها
    db = SessionLocal()
    try:
        p = db.query(Product).filter(Product.external_product_id == "UNREACHABLE-TEST").first()
        p.external_product_id = "SUP-TEST-1"
        db.commit()
    finally:
        db.close()
