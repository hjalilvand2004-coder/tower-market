"""تست یکپارچه‌سازی: webhook با HMAC، dedupe، outbox/DLQ، گزارش مغایرت."""
import hashlib
import hmac
import json

from app.core.config import get_settings
from tests.conftest import auth, login

WEBHOOK_SECRET = "mock-webhook-secret"


def _sign(body: bytes) -> str:
    return hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()


def _webhook(client, provider, payload, sign=True):
    body = json.dumps(payload).encode()
    headers = {"Content-Type": "application/json"}
    if sign:
        headers["X-Signature"] = _sign(body)
    return client.post(f"/api/v1/integrations/{provider}/webhooks",
                       content=body, headers=headers)


def test_webhook_rejects_bad_signature(client, world):
    r = _webhook(client, "mock", {"event_id": "e1", "type": "stock.updated",
                                  "data": {"external_product_id": "SUP-TEST-1",
                                           "available_qty": 50}},
                 sign=False)
    assert r.status_code == 401


def test_webhook_updates_stock_and_dedupes(client, world):
    payload = {"event_id": "e2", "type": "stock.updated",
               "data": {"external_product_id": "SUP-TEST-1", "available_qty": 77}}
    r = _webhook(client, "mock", payload)
    assert r.status_code == 200
    assert r.json()["status"] == "processed"

    # همان event_id → تکراری؛ هیچ رکورد جدیدی ساخته نمی‌شود
    r2 = _webhook(client, "mock", payload)
    assert r2.json()["status"] == "duplicate"

    from app.core.db import SessionLocal
    from app.models import ExternalCatalogCache, IntegrationEvent
    db = SessionLocal()
    try:
        row = db.query(ExternalCatalogCache).filter(
            ExternalCatalogCache.external_product_id == "SUP-TEST-1").first()
        assert row.available_qty == 77
        cnt = db.query(IntegrationEvent).filter(
            IntegrationEvent.external_event_id == "e2").count()
        assert cnt == 1
    finally:
        db.close()


def test_supply_confirmation_updates_item(client, world):
    """وضعیت تأمین پس از webhook تأیید، به supplied می‌رود."""
    # سفارش زنجیره‌ای بساز، پرداخت، پذیرش فروشنده → درخواست تأمین
    s_token = login(client, world["seller2_phone"])
    token, order = _chain_order(client, world)
    sub = order["seller_orders"][0]
    client.post(f"/api/v1/seller/orders/{sub['id']}/accept", headers=auth(s_token), json={})

    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    item = r.json()["seller_orders"][0]["items"][0]
    assert item["supply_status"] in ("pending_supply", "supplied")

    if item["supply_status"] == "pending_supply":
        ref = item["supply_external_ref"]
        r = _webhook(client, "mock", {"event_id": f"sc-{ref}", "type": "supply.confirmed",
                                      "data": {"ref": ref}})
        assert r.status_code == 200
        r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
        assert r.json()["seller_orders"][0]["items"][0]["supply_status"] == "supplied"


def _chain_order(client, world):
    token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": "chain-1"},
                    json={"items": [{"offer_id": world["offer3_id"], "qty": 1}],
                          "deliveries": [{"seller_profile_id": world["profile2_id"],
                                          "method": "door"}]})
    assert r.status_code == 200, r.text
    order = r.json()
    client.post(f"/api/v1/payments/{order['payment']['id']}/verify",
                headers=auth(token), json={})
    return token, order


def test_outbox_dead_letter_after_max_retries(client, world):
    """رخداد با تأمین‌کنندهٔ ناشناخته بعد از ۵ تلاش به DLQ می‌رود."""
    from app.core.db import SessionLocal
    from app.core.security import now_utc
    from app.models import IntegrationDirection, IntegrationEvent, IntegrationEventStatus
    from app.services import integration_service

    db = SessionLocal()
    try:
        db.add(IntegrationEvent(provider="http", direction=IntegrationDirection.outbound,
                                event_type="accounting.test", payload={"x": 1},
                                status=IntegrationEventStatus.pending, created_at=now_utc()))
        db.commit()
        from datetime import timedelta
        for _ in range(6):
            # جلو زدن زمان‌بندی retry برای تست سریع
            for e0 in db.query(IntegrationEvent).filter(
                    IntegrationEvent.event_type == "accounting.test").all():
                e0.next_retry_at = now_utc() - timedelta(seconds=1)
            db.commit()
            integration_service.dispatch_outbox(db, limit=10)
            db.commit()
        ev = db.query(IntegrationEvent).filter(
            IntegrationEvent.event_type == "accounting.test").first()
        assert ev.status == IntegrationEventStatus.dead.value
        assert ev.attempts == 5
        assert ev.last_error  # علت خطا ثبت شده
    finally:
        db.close()


def test_reconciliation_report(client, world):
    s_token = login(client, world["seller2_phone"])
    r = client.get("/api/v1/integrations/supply/catalog", headers=auth(s_token))
    assert r.status_code == 200
    assert any(i["external_product_id"] == "SUP-TEST-1" for i in r.json()["items"])

    a_token = login(client, world["admin_phone"])
    # گزارش مغایرت فقط برای ابرمدیر است
    r = client.get("/api/v1/admin/integration/reconciliation", headers=auth(a_token))
    assert r.status_code == 403
