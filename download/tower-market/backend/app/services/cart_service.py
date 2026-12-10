"""سبد خرید چندفروشنده‌ای — هر سبد فقط متعلق به یک بازار است."""
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, ValidationError
from app.core.security import now_utc
from app.models import (Cart, CartItem, CartStatus, Offer, OfferStatus, SellerProfile,
                        SellerProfileStatus, SupplySource)
from app.services import fulfillment_service, inventory_service


def get_active_cart(db: Session, market_id: int, user_id: int, *, create: bool = True) -> Cart | None:
    cart = db.query(Cart).filter(
        Cart.market_id == market_id, Cart.user_id == user_id,
        Cart.status == CartStatus.active,
    ).first()
    if cart is None and create:
        cart = Cart(market_id=market_id, user_id=user_id)
        db.add(cart)
        db.flush()
    return cart


def _validate_offer(db: Session, offer: Offer) -> None:
    if offer.market_id != offer.market_id or offer.status != OfferStatus.active:
        raise ValidationError("این عرضه فعال نیست")
    profile = db.get(SellerProfile, offer.seller_profile_id)
    if profile is None or profile.status != SellerProfileStatus.approved:
        raise ValidationError("فروشندهٔ این عرضه فعال نیست")


def add_item(db: Session, cart: Cart, *, offer_id: int, qty: int) -> CartItem:
    offer = db.get(Offer, offer_id)
    if offer is None or offer.market_id != cart.market_id:
        raise NotFound("عرضه در این بازار یافت نشد")
    _validate_offer(db, offer)

    qty = int(qty)
    if qty < offer.min_order_qty:
        raise ValidationError(f"حداقل خرید این عرضه {offer.min_order_qty} است")
    if offer.max_order_qty and qty > offer.max_order_qty:
        raise ValidationError(f"حداکثر خرید این عرضه {offer.max_order_qty} است")

    existing = db.query(CartItem).filter(CartItem.cart_id == cart.id, CartItem.offer_id == offer_id).first()
    new_qty = qty + (existing.qty if existing else 0)
    if offer.max_order_qty and new_qty > offer.max_order_qty:
        raise ValidationError("مجموع تعداد بیش از حداکثر خرید است")
    available = inventory_service.available_qty(db, offer)
    if new_qty > available:
        raise Conflict("موجودی کافی نیست", code="insufficient_stock")

    if existing:
        existing.qty = new_qty
        item = existing
    else:
        item = CartItem(cart_id=cart.id, offer_id=offer_id, qty=qty, added_at=now_utc())
        db.add(item)
    db.flush()
    return item


def update_item(db: Session, cart: Cart, item_id: int, *, qty: int) -> CartItem:
    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.cart_id == cart.id).first()
    if item is None:
        raise NotFound("قلم سبد یافت نشد")
    offer = db.get(Offer, item.offer_id)
    if qty < offer.min_order_qty:
        raise ValidationError(f"حداقل خرید این عرضه {offer.min_order_qty} است")
    if offer.max_order_qty and qty > offer.max_order_qty:
        raise ValidationError(f"حداکثر خرید این عرضه {offer.max_order_qty} است")
    if qty > inventory_service.available_qty(db, offer):
        raise Conflict("موجودی کافی نیست", code="insufficient_stock")
    item.qty = qty
    db.flush()
    return item


def remove_item(db: Session, cart: Cart, item_id: int) -> None:
    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.cart_id == cart.id).first()
    if item is None:
        raise NotFound("قلم سبد یافت نشد")
    db.delete(item)
    db.flush()


def cart_summary(db: Session, cart: Cart) -> dict:
    """اقلام به تفکیک فروشنده + وضعیت موجودی هر قلم."""
    items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
    sellers: dict[int, dict] = {}
    for it in items:
        offer = db.get(Offer, it.offer_id)
        _validate_offer(db, offer)
        product = offer  # جزئیات در serializer روتینگ ساخته می‌شود
        sp = sellers.setdefault(offer.seller_profile_id, {
            "seller_profile_id": offer.seller_profile_id, "items": [],
            "subtotal_rials": 0, "delivery_fee_rials": 0,
        })
        available = inventory_service.available_qty(db, offer)
        in_stock = it.qty <= available
        line_total = offer.price_rials * it.qty
        sp["items"].append({
            "cart_item_id": it.id, "offer_id": offer.id, "qty": it.qty,
            "unit_price_rials": offer.price_rials, "total_price_rials": line_total,
            "in_stock": in_stock, "available_qty": available,
            "supply_source": offer.supply_source,
            # گزینه‌های «دریافت از فروشگاه برج» با هزینهٔ افشاشده — انتخاب پیش از پرداخت (v1.13)
            "node_options": fulfillment_service.delivery_options(db, offer),
        })
        sp["subtotal_rials"] += line_total
        fee = offer.delivery_fee_rials
        if offer.free_delivery_over_rials and sp["subtotal_rials"] >= offer.free_delivery_over_rials:
            fee = 0
        sp["delivery_fee_rials"] = max(sp["delivery_fee_rials"], fee)
    return {
        "cart_id": cart.id,
        "sellers": list(sellers.values()),
        "total_rials": sum(s["subtotal_rials"] + s["delivery_fee_rials"] for s in sellers.values()),
    }


def mark_converted(db: Session, cart: Cart, order_id: int) -> None:
    cart.status = CartStatus.converted
    cart.converted_order_id = order_id
    db.flush()
