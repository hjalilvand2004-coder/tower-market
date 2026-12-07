"""موجودی و رزرو — رزرو موجودی شخصی با UPDATE شرطی اتمیک انجام می‌شود.

این الگو در PostgreSQL و SQLite اتمیک است و خرید هم‌زمان هرگز موجب
فروش بیش از موجودی نمی‌شود (معیار پذیرش بند ۱۳ سند).
"""
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.errors import Conflict, ServiceUnavailable
from app.models import (ExternalCatalogCache, InventoryBalance, InventoryReservation,
                        Offer, ReservationStatus, SupplySource)


def get_balance(db: Session, offer_id: int) -> InventoryBalance | None:
    return db.query(InventoryBalance).filter(InventoryBalance.offer_id == offer_id).first()


def ensure_balance(db: Session, offer: Offer, initial: int = 0) -> InventoryBalance:
    bal = get_balance(db, offer.id)
    if bal is None:
        bal = InventoryBalance(offer_id=offer.id, market_id=offer.market_id,
                               on_hand=max(0, initial), reserved=0)
        db.add(bal)
        db.flush()
    return bal


def set_stock(db: Session, offer: Offer, on_hand: int) -> InventoryBalance:
    if offer.supply_source != SupplySource.seller_own:
        raise Conflict("موجودی این عرضه از زنجیرهٔ تأمین می‌آید و اینجا ویرایش نمی‌شود")
    if on_hand < 0:
        raise Conflict("موجودی نمی‌تواند منفی باشد")
    bal = ensure_balance(db, offer)
    bal.on_hand = on_hand
    db.flush()
    return bal


def available_qty(db: Session, offer: Offer) -> int:
    """مقدار قابل سفارش — برای عرضهٔ زنجیره‌ای از کش آخرین وضعیت تأمین‌کننده."""
    if offer.supply_source == SupplySource.seller_own:
        bal = get_balance(db, offer.id)
        return bal.available if bal else 0
    cache = db.query(ExternalCatalogCache).filter(
        ExternalCatalogCache.provider == "mock",
        ExternalCatalogCache.external_product_id == _external_id_of(db, offer),
    ).first()
    return cache.available_qty if cache else 0


def _external_id_of(db: Session, offer: Offer) -> str | None:
    from app.models import Product
    product = db.get(Product, offer.product_id)
    return product.external_product_id if product else None


def reserve_own(db: Session, offer: Offer, qty: int) -> InventoryBalance:
    """رزرو اتمیک از موجودی شخصی فروشنده.

    UPDATE inventory_balances SET reserved = reserved + :qty
    WHERE offer_id = :id AND (on_hand - reserved) >= :qty
    اگر ردیفی آپدیت نشود یعنی موجودی کافی نیست (بدون هیچ مسابقه‌ای oversell رخ نمی‌دهد).
    """
    ensure_balance(db, offer)
    res = db.execute(
        update(InventoryBalance)
        .where(
            InventoryBalance.offer_id == offer.id,
            (InventoryBalance.on_hand - InventoryBalance.reserved) >= qty,
        )
        .values(reserved=InventoryBalance.reserved + qty)
    )
    if res.rowcount == 0:
        raise Conflict("موجودی کافی برای این عرضه موجود نیست", code="insufficient_stock")
    db.flush()
    return get_balance(db, offer.id)


def release_own(db: Session, offer_id: int, qty: int) -> None:
    """آزادسازی رزرو (در شکست پرداخت، لغو، انقضا یا رد سفارش)."""
    res = db.execute(
        update(InventoryBalance)
        .where(InventoryBalance.offer_id == offer_id, InventoryBalance.reserved >= qty)
        .values(reserved=InventoryBalance.reserved - qty)
    )
    if res.rowcount == 0:
        raise Conflict("رزرو برای آزادسازی یافت نشد")


def consume_own(db: Session, offer_id: int, qty: int) -> None:
    """در پذیرش سفارش: کالا از on_hand خارج و رزرو مصرف می‌شود."""
    res = db.execute(
        update(InventoryBalance)
        .where(InventoryBalance.offer_id == offer_id,
               InventoryBalance.reserved >= qty, InventoryBalance.on_hand >= qty)
        .values(on_hand=InventoryBalance.on_hand - qty, reserved=InventoryBalance.reserved - qty)
    )
    if res.rowcount == 0:
        raise Conflict("رزرو برای مصرف یافت نشد")


def create_reservation(db: Session, *, market_id: int, offer_id: int, order_item_id: int,
                       qty: int, expires_at=None) -> InventoryReservation:
    r = InventoryReservation(market_id=market_id, offer_id=offer_id, order_item_id=order_item_id,
                             qty=qty, status=ReservationStatus.reserved, expires_at=expires_at)
    db.add(r)
    db.flush()
    return r
