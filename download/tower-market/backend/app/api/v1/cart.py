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
    """مسیر اجرای هر قلم: node_id خالی = تحویل مستقیم فروشنده (v1.13)."""
    offer_id: int
    node_id: int | None = None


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
