"""سفارش‌های خریدار: فهرست، جزئیات، لغو، شکایت و ثبت نظر."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, PageParams, require_active_member
from app.core.errors import Conflict, NotFound, ValidationError
from app.models import (MarketRules, Order, OrderItem, OrderStatus, ProductReview,
                        SellerOrder, SellerOrderStatus)
from app.services import dispute_service, order_service
from app.api.v1.serializers import serialize_dispute, serialize_order, serialize_review

router = APIRouter(tags=["orders"])


@router.get("/me/orders")
def my_orders(db: Session = Depends(get_db), user: CurrentUser = None,
              page: PageParams = None, status: str | None = None,
              market_id: int | None = None):
    q = db.query(Order).filter(Order.buyer_id == user.id)
    if status:
        q = q.filter(Order.status == status)
    if market_id:
        q = q.filter(Order.market_id == market_id)
    total = q.count()
    rows = q.order_by(Order.id.desc()).offset(page.offset).limit(page.page_size).all()
    return {"items": [serialize_order(db, o) for o in rows],
            "total": total, "page": page.page, "page_size": page.page_size}


@router.get("/me/orders/{order_id}")
def my_order(order_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    order = order_service.get_buyer_order(db, order_id, user)
    return serialize_order(db, order)


@router.get("/me/orders/{order_id}/receipt")
def order_receipt(order_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    """رسید شفاف سفارش (v1.15) — اجزای مبلغ نهایی، مسئول تحویل هر بخش و مسیر اقدام."""
    from app.services import fulfillment_service
    order = order_service.get_buyer_order(db, order_id, user)
    return fulfillment_service.order_receipt(db, order)


class GroupRerouteIn(BaseModel):
    """تصمیم خریدار پس از شکست/تعطیلی گره: بازگشت وجه بخش یا تحویل مستقیم (v1.15)."""
    mode: str  # refund | direct


@router.post("/me/seller-orders/{seller_order_id}/groups/{group_id}/reroute")
def reroute_group(seller_order_id: int, group_id: int, payload: GroupRerouteIn,
                  db: Session = Depends(get_db), user: CurrentUser = None):
    from app.models import FulfillmentGroup
    from app.services import fulfillment_service
    sub = db.get(SellerOrder, seller_order_id)
    if sub is None:
        raise NotFound("زیرسفارش یافت نشد")
    order = db.get(Order, sub.order_id)
    if order is None or order.buyer_id != user.id:
        raise NotFound("زیرسفارش یافت نشد")
    group = db.get(FulfillmentGroup, group_id)
    if group is None or group.seller_order_id != sub.id:
        raise NotFound("گروه اجرا یافت نشد")
    result = fulfillment_service.reroute_failed_group(db, group, user, mode=payload.mode)
    db.commit()
    return result


@router.post("/me/orders/{order_id}/cancel")
def cancel_order(order_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    order = order_service.get_buyer_order(db, order_id, user)
    order_service.buyer_cancel_order(db, order, user)
    db.commit()
    return serialize_order(db, order)


@router.post("/me/orders/{order_id}/seller-orders/{seller_order_id}/cancel")
def cancel_seller_order(order_id: int, seller_order_id: int,
                        db: Session = Depends(get_db), user: CurrentUser = None):
    order = order_service.get_buyer_order(db, order_id, user)
    sub = db.query(SellerOrder).filter(
        SellerOrder.id == seller_order_id, SellerOrder.order_id == order.id).first()
    if sub is None:
        raise NotFound("زیرسفارش یافت نشد")
    order_service.buyer_cancel_seller_order(db, sub, user)
    db.commit()
    return serialize_order(db, order)


class GroupCancelIn(BaseModel):
    reason: str | None = None


@router.post("/me/seller-orders/{seller_order_id}/groups/{group_id}/cancel")
def cancel_fulfillment_group(seller_order_id: int, group_id: int, payload: GroupCancelIn,
                             db: Session = Depends(get_db), user: CurrentUser = None):
    """لغو یک گروه اجرا (مثلاً دریافت از فروشگاه) — بقیهٔ گروه‌ها و زیرسفارش بی‌تأثیر می‌مانند."""
    from app.models import FulfillmentGroup
    from app.services import fulfillment_service
    sub = db.get(SellerOrder, seller_order_id)
    if sub is None:
        raise NotFound("زیرسفارش یافت نشد")
    order = db.get(Order, sub.order_id)
    if order is None or order.buyer_id != user.id:
        raise NotFound("زیرسفارش یافت نشد")
    group = db.get(FulfillmentGroup, group_id)
    if group is None or group.seller_order_id != sub.id:
        raise NotFound("گروه اجرا یافت نشد")
    fulfillment_service.cancel_group_by_buyer(db, group, user, reason=payload.reason)
    db.commit()
    return serialize_order(db, order)


class DisputeIn(BaseModel):
    title: str
    description: str | None = None
    seller_order_id: int | None = None


@router.post("/me/orders/{order_id}/disputes")
def create_dispute(order_id: int, payload: DisputeIn,
                   db: Session = Depends(get_db), user: CurrentUser = None):
    order = order_service.get_buyer_order(db, order_id, user)
    dispute = dispute_service.create(db, order, user, title=payload.title,
                                     description=payload.description,
                                     seller_order_id=payload.seller_order_id)
    db.commit()
    return serialize_dispute(db, dispute)


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: str | None = None


@router.post("/me/seller-orders/{seller_order_id}/reviews")
def create_review(seller_order_id: int, payload: ReviewIn,
                  db: Session = Depends(get_db), user: CurrentUser = None):
    sub = db.get(SellerOrder, seller_order_id)
    if sub is None:
        raise NotFound("زیرسفارش یافت نشد")
    order = db.get(Order, sub.order_id)
    if order.buyer_id != user.id:
        raise NotFound("زیرسفارش یافت نشد")
    if sub.status != SellerOrderStatus.delivered:
        raise Conflict("ثبت نظر فقط پس از تحویل امکان دارد")
    rules = db.get(MarketRules, sub.market_id)
    if rules is None or not rules.allow_reviews:
        raise Conflict("نظردهی در این بازار فعال نیست")
    existing = db.query(ProductReview).filter(ProductReview.seller_order_id == sub.id).first()
    if existing is not None:
        raise Conflict("برای این خرید قبلاً نظر ثبت شده است")
    first_item = db.query(OrderItem).filter(OrderItem.seller_order_id == sub.id).first()
    if first_item is None:
        raise ValidationError("اقلام سفارش یافت نشد")
    review = ProductReview(
        market_id=sub.market_id, seller_order_id=sub.id,
        product_id=first_item.product_id, offer_id=first_item.offer_id,
        buyer_id=user.id, rating=payload.rating, text=payload.text,
    )
    db.add(review)
    db.commit()
    return serialize_review(db, review)
