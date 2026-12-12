"""سبد خرید و چک‌اوت — با پشتیبانی Idempotency-Key."""
from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member
from app.core.idempotency import run_idempotent
from app.models import Membership
from app.services import cart_service, checkout_service
from app.api.v1.serializers import serialize_order

router = APIRouter(prefix="/markets/{market_id}", tags=["cart"])


@router.get("/cart")
def get_cart(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
             membership: Membership = Depends(require_active_member)):
    cart = cart_service.get_active_cart(db, market_id, user.id)
    db.commit()
    return cart_service.cart_summary(db, cart)


class AddItemIn(BaseModel):
    offer_id: int
    qty: int = Field(ge=1)


@router.post("/cart/items")
def add_cart_item(market_id: int, payload: AddItemIn, db: Session = Depends(get_db),
                  user: CurrentUser = None,
                  membership: Membership = Depends(require_active_member)):
    cart = cart_service.get_active_cart(db, market_id, user.id)
    item = cart_service.add_item(db, cart, offer_id=payload.offer_id, qty=payload.qty)
    db.commit()
    return {"id": item.id, "qty": item.qty}


class UpdateItemIn(BaseModel):
    qty: int = Field(ge=1)


@router.patch("/cart/items/{item_id}")
def update_cart_item(market_id: int, item_id: int, payload: UpdateItemIn,
                     db: Session = Depends(get_db), user: CurrentUser = None,
                     membership: Membership = Depends(require_active_member)):
    cart = cart_service.get_active_cart(db, market_id, user.id, create=False)
    item = cart_service.update_item(db, cart, item_id, qty=payload.qty)
    db.commit()
    return {"id": item.id, "qty": item.qty}


@router.delete("/cart/items/{item_id}")
def remove_cart_item(market_id: int, item_id: int, db: Session = Depends(get_db),
                     user: CurrentUser = None,
                     membership: Membership = Depends(require_active_member)):
    cart = cart_service.get_active_cart(db, market_id, user.id, create=False)
    cart_service.remove_item(db, cart, item_id)
    db.commit()
    return {"ok": True}


class DeliveryIn(BaseModel):
    seller_profile_id: int
    method: str = "door"
    address_text: str | None = None
    unit_number: str | None = None
    slot: str | None = None


class ItemPathIn(BaseModel):
    """مسیر اجرای هر قلم: node_id خالی = تحویل مستقیم فروشنده (v1.13).

    window_id (v1.15): بازهٔ دریافت انتخابی در فروشگاه برج — ظرفیت واقعی؛
    بازهٔ پر شده گزینهٔ خریدار نیست و به‌جای آن بازهٔ جایگزین پیشنهاد می‌شود.
    """
    offer_id: int
    node_id: int | None = None
    window_id: int | None = None


class CheckoutIn(BaseModel):
    items: list[dict] | None = None  # خالی = از سبد خرید
    deliveries: list[DeliveryIn]
    item_paths: list[ItemPathIn] | None = None  # انتخاب «دریافت از فروشگاه برج» برای هر قلم
    buyer_note: str | None = None


@router.post("/checkout")
def checkout(market_id: int, payload: CheckoutIn, request: Request,
             db: Session = Depends(get_db), user: CurrentUser = None,
             membership: Membership = Depends(require_active_member),
             idempotency_key: str | None = Header(default=None)):
    from app.services import membership_service
    market = membership_service.get_market_or_404(db, market_id)
    # پذیرش خرید جدید با سیاست قابلیت‌ها کنترل می‌شود؛ سفارش‌های قبلی مستقل‌اند (v1.16)
    from app.services import feature_service
    feature_service.assert_op_allowed(db, market_id, "retail.accept_new_orders", role="buyer")

    def _do() -> dict:
        order = checkout_service.checkout(
            db, market, user,
            items=payload.items,
            deliveries=[d.model_dump() for d in payload.deliveries],
            buyer_note=payload.buyer_note,
            item_paths=[p.model_dump() for p in (payload.item_paths or [])],
        )
        return serialize_order(db, order)

    response = run_idempotent(db, key=idempotency_key, user_id=user.id,
                              endpoint="checkout", execute=_do)
    db.commit()
    return response


@router.get("/checkout-options")
def checkout_options(market_id: int, offer_id: int | None = None,
                     db: Session = Depends(get_db), user: CurrentUser = None,
                     membership: Membership = Depends(require_active_member)):
    """مقایسهٔ مسیرهای تحویل پیش از پرداخت — با هزینهٔ نهایی واقعی و بازه‌های دارای ظرفیت (v1.15).

    مبنا: سبد فعال خریدار (یا یک عرضهٔ مشخص با offer_id). خروجی به تفکیک فروشنده:
    تحویل مستقیم + گره‌های مجاز با بازه‌های آیندهٔ دارای ظرفیت آزاد و هزینهٔ خدمت
    بر مبنای واقعی اقلام — همان پایه‌ای که در snapshot چک‌اوت ثابت می‌شود.
    """
    from app.models import (CartItem, CartStatus, NodeService, Offer, OfferStatus,
                            SellerProfile, SellerProfileStatus)
    from app.services import fulfillment_service

    cart = cart_service.get_active_cart(db, market_id, user.id, create=False)
    cart_items: list[CartItem] = []
    if offer_id:
        offer = db.get(Offer, offer_id)
        if offer is None or offer.market_id != market_id or offer.status != OfferStatus.active:
            from app.core.errors import NotFound
            raise NotFound("عرضه یافت نشد")
        cart_items = [CartItem(offer_id=offer.id, qty=1)]
    elif cart is not None and cart.status == CartStatus.active:
        cart_items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()

    by_seller: dict[int, list[dict]] = {}
    for ci in cart_items:
        offer = db.get(Offer, ci.offer_id)
        if offer is None or offer.status != OfferStatus.active:
            continue
        by_seller.setdefault(offer.seller_profile_id, []).append(
            {"offer": offer, "qty": ci.qty})

    sellers_out = []
    for seller_profile_id in sorted(by_seller):
        lines = by_seller[seller_profile_id]
        profile = db.get(SellerProfile, seller_profile_id)
        items_total = sum(l["offer"].price_rials * l["qty"] for l in lines)
        delivery_fee = max(l["offer"].delivery_fee_rials for l in lines)
        free_over = next((l["offer"].free_delivery_over_rials
                          for l in lines if l["offer"].free_delivery_over_rials), None)
        if free_over and items_total >= free_over:
            delivery_fee = 0
        offers_out = []
        for l in lines:
            offers_out.append({
                "offer_id": l["offer"].id,
                "title": l["offer"].product.title,
                "qty": l["qty"],
                "line_total_rials": l["offer"].price_rials * l["qty"],
                # گزینه‌های گره برای همین قلم — هزینه بر مبنای کل اقلام فروشنده (نرخ درصدی واقعی)
                "node_options": fulfillment_service.delivery_options(
                    db, l["offer"], items_rials=items_total),
                "delivery_methods": l["offer"].delivery_methods,
                "delivery_fee_rials": l["offer"].delivery_fee_rials,
                "free_delivery_over_rials": l["offer"].free_delivery_over_rials,
            })
        sellers_out.append({
            "seller_profile_id": seller_profile_id,
            "seller_name": profile.display_name if profile else None,
            "items_total_rials": items_total,
            "direct": {
                "label": "تحویل مستقیم فروشنده",
                "promise": "هماهنگی با فروشنده؛ هزینهٔ ارسال روی کارت کالا",
                "delivery_fee_rials": delivery_fee,
                "free_delivery_over_rials": free_over,
            },
            "offers": offers_out,
        })
    return {"market_id": market_id, "sellers": sellers_out}
