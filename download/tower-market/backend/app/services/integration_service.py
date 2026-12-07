"""لایهٔ یکپارچه‌سازی با زنجیرهٔ تأمین: provider registry، هم‌گام‌سازی کاتالوگ،
رزرو/آزادسازی، درخواست تأمین، webhook با امضا و dedupe، صف Outbox با retry و DLQ،
و گزارش مغایرت.

اصل مهم: قطع اتصال زنجیرهٔ تأمین هرگز به نمایش موفقیت کاذب تأمین منجر نمی‌شود —
هر خطا Exception می‌دهد و رکورد مربوطه با وضعیت failed/failed_needs_attention ثبت می‌شود.
"""
import secrets
from datetime import timedelta

import httpx
from sqlalchemy import func, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AuthError, NotFound, ServiceUnavailable
from app.core.security import now_utc, verify_hmac
from app.models import (ExternalCatalogCache, ExternalMapping, IntegrationConfig,
                        IntegrationDirection, IntegrationEvent, IntegrationEventStatus,
                        Offer, OrderItem, Product, SellerOrder, SellerProfile, SupplyItemStatus)
from app.services import notification_service
from app.services.integration.provider import ProviderError, SupplyChainProvider

DEFAULT_MOCK_WEBHOOK_SECRET = "mock-webhook-secret"
_MAX_ATTEMPTS = 5


# ---------------------------------------------------------------- providers
class MockSupplyChainProvider(SupplyChainProvider):
    """پیاده‌سازی مرجع قرارداد — وضعیت «سامانهٔ خارجی» در ExternalCatalogCache شبیه‌سازی می‌شود.

    برای تست قطع اتصال، شناسهٔ کالایی که با UNREACHABLE شروع شود همیشه خطا می‌دهد.
    """

    name = "mock"

    def _get_cache(self, db: Session, external_product_id: str) -> ExternalCatalogCache:
        row = db.query(ExternalCatalogCache).filter(
            ExternalCatalogCache.provider == self.name,
            ExternalCatalogCache.external_product_id == external_product_id,
        ).first()
        if row is None:
            raise ProviderError("کالا در سامانهٔ تأمین یافت نشد")
        return row

    def fetch_catalog(self, db: Session) -> list[dict]:
        rows = db.query(ExternalCatalogCache).filter(ExternalCatalogCache.provider == self.name).all()
        return [{
            "external_product_id": r.external_product_id, "title": r.title,
            "category": r.category_name, "unit": r.unit_label,
            "base_price_rials": r.base_price_rials, "available_qty": r.available_qty,
            "lead_time_hours": r.lead_time_hours, "payload": r.payload,
        } for r in rows]

    def fetch_stock(self, db: Session, external_product_id: str) -> dict:
        r = self._get_cache(db, external_product_id)
        return {"available_qty": r.available_qty, "lead_time_hours": r.lead_time_hours,
                "base_price_rials": r.base_price_rials}

    def _external_event(self, db: Session, event_type: str, ref: str, payload: dict) -> None:
        db.add(IntegrationEvent(
            provider=self.name, direction=IntegrationDirection.outbound,
            event_type=event_type, external_event_id=ref, payload=payload,
            status=IntegrationEventStatus.sent, attempts=1,
            processed_at=now_utc(), created_at=now_utc(),
        ))

    def reserve(self, db: Session, external_product_id: str, qty: int, idempotency_key: str) -> str:
        if external_product_id.startswith("UNREACHABLE"):
            raise ProviderError("سامانهٔ تأمین پاسخ نمی‌دهد (شبیه‌سازی قطعی)")
        # idempotency: اگر همین کلید قبلاً رزرو کرده، همان ref را برگردان
        prior = db.query(IntegrationEvent).filter(
            IntegrationEvent.provider == self.name,
            IntegrationEvent.event_type == "stock.reserved",
            IntegrationEvent.payload["idempotency_key"].as_string() == idempotency_key,
        ).first()
        if prior is not None:
            return prior.external_event_id

        res = db.execute(
            update(ExternalCatalogCache)
            .where(ExternalCatalogCache.provider == self.name,
                   ExternalCatalogCache.external_product_id == external_product_id,
                   ExternalCatalogCache.available_qty >= qty)
            .values(available_qty=ExternalCatalogCache.available_qty - qty)
        )
        if res.rowcount == 0:
            raise ProviderError("موجودی تأمین‌کننده کافی نیست")
        ref = f"RES-{secrets.token_hex(5).upper()}"
        self._external_event(db, "stock.reserved", ref, {
            "external_product_id": external_product_id, "qty": qty,
            "idempotency_key": idempotency_key,
        })
        return ref

    def release(self, db: Session, external_ref: str) -> None:
        ev = db.query(IntegrationEvent).filter(
            IntegrationEvent.provider == self.name,
            IntegrationEvent.external_event_id == external_ref,
            IntegrationEvent.event_type == "stock.reserved",
        ).first()
        if ev is None:
            raise ProviderError("رزرو در سامانهٔ تأمین یافت نشد")
        payload = ev.payload or {}
        db.execute(
            update(ExternalCatalogCache)
            .where(ExternalCatalogCache.provider == self.name,
                   ExternalCatalogCache.external_product_id == payload.get("external_product_id"))
            .values(available_qty=ExternalCatalogCache.available_qty + int(payload.get("qty") or 0))
        )
        self._external_event(db, "stock.released", f"{external_ref}-R", {"released_ref": external_ref})

    def create_supply_request(self, db: Session, external_product_id: str, qty: int,
                              internal_ref: str, idempotency_key: str) -> str:
        if external_product_id.startswith("UNREACHABLE"):
            raise ProviderError("سامانهٔ تأمین پاسخ نمی‌دهد (شبیه‌سازی قطعی)")
        self._get_cache(db, external_product_id)  # وجود کالا
        ref = f"SUP-{secrets.token_hex(5).upper()}"
        self._external_event(db, "supply.requested", ref, {
            "external_product_id": external_product_id, "qty": qty,
            "internal_ref": internal_ref, "idempotency_key": idempotency_key,
        })
        return ref

    def get_supply_status(self, db: Session, external_ref: str) -> str:
        ev = db.query(IntegrationEvent).filter(
            IntegrationEvent.provider == self.name,
            IntegrationEvent.external_event_id == external_ref,
        ).first()
        return "confirmed" if ev else "pending"


class GenericHttpProvider(SupplyChainProvider):
    """آداپتور REST عمومی مطابق قرارداد docs/integration-contract.md — برای اتصال به سامانهٔ واقعی."""

    name = "http"

    def __init__(self, base_url: str | None, api_key: str | None, timeout: int):
        self.base_url = (base_url or "").rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def _headers(self) -> dict:
        if not self.base_url:
            raise ProviderError("آدرس سامانهٔ تأمین پیکربندی نشده است")
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def _request(self, method: str, path: str, json_body: dict | None = None) -> dict:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.request(method, f"{self.base_url}{path}",
                                      json=json_body, headers=self._headers())
                resp.raise_for_status()
                return resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderError(f"خطای ارتباط با سامانهٔ تأمین: {exc}") from exc

    def fetch_catalog(self, db: Session) -> list[dict]:
        return self._request("GET", "/api/v1/catalog").get("items", [])

    def fetch_stock(self, db: Session, external_product_id: str) -> dict:
        return self._request("GET", f"/api/v1/stock/{external_product_id}")

    def reserve(self, db: Session, external_product_id: str, qty: int, idempotency_key: str) -> str:
        data = self._request("POST", "/api/v1/stock/reserve", {
            "external_product_id": external_product_id, "qty": qty,
            "idempotency_key": idempotency_key})
        return data["reservation_ref"]

    def release(self, db: Session, external_ref: str) -> None:
        self._request("POST", "/api/v1/stock/release", {"reservation_ref": external_ref})

    def create_supply_request(self, db: Session, external_product_id: str, qty: int,
                              internal_ref: str, idempotency_key: str) -> str:
        data = self._request("POST", "/api/v1/supply-requests", {
            "external_product_id": external_product_id, "qty": qty,
            "internal_ref": internal_ref, "idempotency_key": idempotency_key})
        return data["supply_ref"]

    def get_supply_status(self, db: Session, external_ref: str) -> str:
        return self._request("GET", f"/api/v1/supply-requests/{external_ref}").get("status", "pending")


def get_provider(name: str | None, db: Session) -> SupplyChainProvider:
    s = get_settings()
    name = name or s.supply_provider
    if name == "mock":
        return MockSupplyChainProvider()
    if name == "http":
        cfg = db.query(IntegrationConfig).filter(IntegrationConfig.provider == "http").first()
        return GenericHttpProvider(cfg.base_url if cfg else None,
                                   cfg.api_key_secret if cfg else None,
                                   s.supply_timeout_seconds)
    raise NotFound(f"تأمین‌کنندهٔ «{name}» تعریف نشده است")


def provider_webhook_secret(db: Session, provider_name: str) -> str:
    cfg = db.query(IntegrationConfig).filter(
        IntegrationConfig.provider == provider_name).first()
    if cfg and cfg.webhook_secret:
        return cfg.webhook_secret
    if provider_name == "mock":
        return DEFAULT_MOCK_WEBHOOK_SECRET
    raise NotFound("امرکت webhook این تأمین‌کننده پیکربندی نشده است")


# ---------------------------------------------------------------- catalog sync
def sync_catalog(db: Session, provider_name: str | None = None) -> int:
    provider = get_provider(provider_name, db)
    try:
        items = provider.fetch_catalog(db)
    except ProviderError as exc:
        raise ServiceUnavailable(f"هم‌گام‌سازی کاتالوگ ناموفق بود: {exc}")
    fetched = now_utc()
    for item in items:
        row = db.query(ExternalCatalogCache).filter(
            ExternalCatalogCache.provider == provider.name,
            ExternalCatalogCache.external_product_id == item["external_product_id"],
        ).first()
        if row is None:
            row = ExternalCatalogCache(provider=provider.name,
                                       external_product_id=item["external_product_id"])
            db.add(row)
        row.title = item.get("title") or row.title
        row.category_name = item.get("category")
        row.unit_label = item.get("unit")
        row.base_price_rials = int(item.get("base_price_rials") or 0)
        row.available_qty = int(item.get("available_qty") or 0)
        row.lead_time_hours = int(item.get("lead_time_hours") or 24)
        row.payload = item.get("payload") or {}
        row.fetched_at = fetched
    db.flush()
    return len(items)


def refresh_stock_for_offer(db: Session, offer_id: int) -> dict:
    """بررسی موجودی لحظه‌ای برای یک عرضهٔ زنجیره‌ای."""
    offer = db.get(Offer, offer_id)
    if offer is None:
        raise NotFound("عرضه یافت نشد")
    product = db.get(Product, offer.product_id)
    if not product.external_product_id:
        raise NotFound("این عرضه به کالای زنجیرهٔ تأمین متصل نیست")
    provider = get_provider(None, db)
    try:
        stock = provider.fetch_stock(db, product.external_product_id)
    except ProviderError as exc:
        raise ServiceUnavailable(f"دریافت موجودی ناموفق بود: {exc}")
    row = db.query(ExternalCatalogCache).filter(
        ExternalCatalogCache.provider == provider.name,
        ExternalCatalogCache.external_product_id == product.external_product_id,
    ).first()
    if row:
        row.available_qty = int(stock.get("available_qty") or 0)
        row.lead_time_hours = int(stock.get("lead_time_hours") or row.lead_time_hours)
        row.fetched_at = now_utc()
    return stock


# ---------------------------------------------------------------- reservation & supply
def reserve_supply(db: Session, *, product: Product, qty: int, idempotency_key: str) -> str:
    """رزرو در سامانهٔ تأمین — هر خطا ServiceUnavailable می‌دهد (بدون موفقیت کاذب)."""
    provider = get_provider(None, db)
    try:
        return provider.reserve(db, product.external_product_id, qty, idempotency_key)
    except ProviderError as exc:
        raise ServiceUnavailable(f"رزرو در سامانهٔ تأمین ناموفق بود: {exc}")


def release_supply(db: Session, external_ref: str) -> None:
    provider = get_provider(None, db)
    try:
        provider.release(db, external_ref)
    except ProviderError as exc:
        # آزادسازی ناموفق → رخداد برای رسیدگی دستی ثبت می‌شود
        db.add(IntegrationEvent(
            provider=provider.name, direction=IntegrationDirection.outbound,
            event_type="stock.release_failed", payload={"external_ref": external_ref},
            status=IntegrationEventStatus.dead, attempts=1, last_error=str(exc),
            created_at=now_utc(),
        ))


def create_supply_request_for_item(db: Session, *, item, product: Product) -> str:
    provider = get_provider(None, db)
    ref = provider.create_supply_request(
        db, product.external_product_id, item.qty,
        internal_ref=f"order_item:{item.id}",
        idempotency_key=f"supply-{item.id}",
    )
    db.add(ExternalMapping(provider=provider.name, entity_type="supply_request",
                           internal_id=item.id, external_id=ref))
    return ref


# ---------------------------------------------------------------- webhooks
def handle_webhook(db: Session, provider_name: str, *, body: bytes, signature: str | None,
                   sent_event_id: str | None, event_type: str, data: dict) -> dict:
    secret = provider_webhook_secret(db, provider_name)
    if not signature or not verify_hmac(body, secret, signature):
        raise AuthError("امضای webhook معتبر نیست")

    if sent_event_id:
        dup = db.query(IntegrationEvent).filter(
            IntegrationEvent.provider == provider_name,
            IntegrationEvent.external_event_id == sent_event_id,
        ).first()
        if dup is not None:
            return {"status": "duplicate", "event_id": sent_event_id}

    event = IntegrationEvent(
        provider=provider_name, direction=IntegrationDirection.inbound,
        event_type=event_type, external_event_id=sent_event_id, payload=data,
        status=IntegrationEventStatus.received, created_at=now_utc(),
    )
    db.add(event)
    db.flush()

    result = {"status": "processed"}
    if event_type == "supply.confirmed":
        item = _item_by_supply_ref(db, data.get("ref"))
        if item is not None:
            item.supply_status = SupplyItemStatus.supplied
    elif event_type == "supply.failed":
        item = _item_by_supply_ref(db, data.get("ref"))
        if item is not None:
            item.supply_status = SupplyItemStatus.failed
            seller_order = db.get(SellerOrder, item.seller_order_id)
            profile = db.get(SellerProfile, seller_order.seller_profile_id) if seller_order else None
            if profile:
                notification_service.notify(
                    db, profile.user_id, type="supply.failed",
                    title="مشکل در تأمین کالا",
                    body="تأمین یکی از اقلام سفارش در سامانهٔ تأمین ناموفق بود؛ رسیدگی کنید.",
                    market_id=seller_order.market_id,
                )
            result = {"status": "processed_with_alert"}
    elif event_type == "stock.updated":
        row = db.query(ExternalCatalogCache).filter(
            ExternalCatalogCache.provider == provider_name,
            ExternalCatalogCache.external_product_id == data.get("external_product_id"),
        ).first()
        if row:
            row.available_qty = int(data.get("available_qty") or row.available_qty)
            row.fetched_at = now_utc()
    else:
        result = {"status": "ignored_unknown_type"}

    event.status = IntegrationEventStatus.processed
    event.processed_at = now_utc()
    return result


def _item_by_supply_ref(db: Session, ref: str | None):
    if not ref:
        return None
    mapping = db.query(ExternalMapping).filter(
        ExternalMapping.entity_type == "supply_request",
        ExternalMapping.external_id == ref,
    ).first()
    if mapping is None:
        return None
    return db.get(OrderItem, mapping.internal_id)


# ---------------------------------------------------------------- outbox / DLQ
def enqueue_event(db: Session, *, provider_name: str, event_type: str, ref_id: int | None,
                  payload: dict) -> IntegrationEvent:
    ev = IntegrationEvent(provider=provider_name, direction=IntegrationDirection.outbound,
                          event_type=event_type, ref_id=ref_id, payload=payload,
                          status=IntegrationEventStatus.pending, created_at=now_utc())
    db.add(ev)
    db.flush()
    return ev


def dispatch_outbox(db: Session, *, limit: int = 20) -> dict:
    """ارسال رخدادهای صف با retry کنترل‌شده؛ بعد از ۵ تلاش به DLQ (status=dead) می‌رود."""
    now = now_utc()
    events = db.query(IntegrationEvent).filter(
        IntegrationEvent.direction == IntegrationDirection.outbound,
        IntegrationEvent.status.in_([IntegrationEventStatus.pending, IntegrationEventStatus.failed]),
    ).limit(limit).all()
    sent, failed = 0, 0
    for ev in events:
        if ev.next_retry_at and ev.next_retry_at > now:
            continue
        try:
            provider = get_provider(ev.provider, db)
            if provider.name == "mock":
                ev.status = IntegrationEventStatus.sent
                ev.processed_at = now_utc()
            else:
                cfg = db.query(IntegrationConfig).filter(
                    IntegrationConfig.provider == ev.provider).first()
                GenericHttpProvider(cfg.base_url if cfg else None,
                                    cfg.api_key_secret if cfg else None,
                                    get_settings().supply_timeout_seconds)._request(
                    "POST", "/api/v1/events", ev.payload or {})
                ev.status = IntegrationEventStatus.sent
                ev.processed_at = now_utc()
            sent += 1
        except Exception as exc:  # noqa: BLE001 — هر خطایی باید retry/dead شود
            ev.attempts += 1
            ev.last_error = str(exc)[:500]
            if ev.attempts >= _MAX_ATTEMPTS:
                ev.status = IntegrationEventStatus.dead
            else:
                ev.status = IntegrationEventStatus.failed
                ev.next_retry_at = now_utc() + timedelta(seconds=30 * (2 ** ev.attempts))
            failed += 1
    return {"sent": sent, "failed": failed}


# ---------------------------------------------------------------- reconciliation
def reconciliation_report(db: Session, provider_name: str | None = None) -> dict:
    provider = get_provider(provider_name, db)
    by_entity: dict[str, int] = {}
    for etype, cnt in db.query(
        ExternalMapping.entity_type,
        func.count(ExternalMapping.id),
    ).filter(ExternalMapping.provider == provider.name).group_by(ExternalMapping.entity_type):
        by_entity[etype] = cnt
    by_status: dict[str, int] = {}
    for status, cnt in db.query(
        IntegrationEvent.status,
        func.count(IntegrationEvent.id),
    ).filter(IntegrationEvent.provider == provider.name).group_by(IntegrationEvent.status):
        by_status[status] = cnt

    dead_events = db.query(IntegrationEvent).filter(
        IntegrationEvent.provider == provider.name,
        IntegrationEvent.status == IntegrationEventStatus.dead,
    ).order_by(IntegrationEvent.id.desc()).limit(20).all()

    supply_products = db.query(Product).filter(
        Product.source == "supply_chain", Product.external_product_id.isnot(None)).all()
    stock_rows = []
    for p in supply_products[:100]:
        cache = db.query(ExternalCatalogCache).filter(
            ExternalCatalogCache.provider == provider.name,
            ExternalCatalogCache.external_product_id == p.external_product_id,
        ).first()
        stock_rows.append({
            "product_id": p.id, "title": p.title,
            "external_product_id": p.external_product_id,
            "cached_available_qty": cache.available_qty if cache else None,
            "cached_at": cache.fetched_at.isoformat() if cache and cache.fetched_at else None,
        })

    return {
        "provider": provider.name,
        "mappings_by_entity": by_entity,
        "events_by_status": by_status,
        "dead_events": [{"id": e.id, "type": e.event_type, "error": e.last_error,
                         "attempts": e.attempts} for e in dead_events],
        "supply_chain_products": stock_rows,
    }
