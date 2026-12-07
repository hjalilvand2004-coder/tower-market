"""نمایندهٔ تحویل — فقط سفارش‌های تخصیص‌یافته (روش تحویل: agent) در بازارهایی که نقش دارد."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser
from app.core.errors import NotFound, PermissionDenied
from app.models import (Delivery, DeliveryMethod, RoleAssignment, SellerOrder,
                        SellerOrderStatus)
from app.services import order_service
from app.api.v1.serializers import serialize_seller_order

router = APIRouter(prefix="/agent", tags=["agent"])


def _ensure_agent(db: Session, user, market_id: int | None) -> None:
    if market_id is None:
        return
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.user_id == user.id,
        RoleAssignment.role == "delivery_agent",
        RoleAssignment.market_id == market_id,
        RoleAssignment.is_active == True,  # noqa: E712
    ).first()
    if ra is None:
        raise PermissionDenied("نقش نمایندهٔ تحویل در این بازار ندارید")


def _get_sub(db: Session, seller_order_id: int) -> SellerOrder:
    sub = db.get(SellerOrder, seller_order_id)
    if sub is None:
        raise NotFound("زیرسفارش یافت نشد")
    return sub


@router.get("/deliveries")
def assigned_deliveries(db: Session = Depends(get_db), user: CurrentUser = None):
    """سفارش‌های آمادهٔ تحویل با روش «نماینده» در بازارهایی که نقش نماینده دارید."""
    my_markets = [m.market_id for m in db.query(RoleAssignment).filter(
        RoleAssignment.user_id == user.id,
        RoleAssignment.role == "delivery_agent",
        RoleAssignment.is_active == True,  # noqa: E712
    ).all() if m.market_id]
    if not my_markets:
        return {"items": []}
    rows = (db.query(Delivery)
            .join(SellerOrder, SellerOrder.id == Delivery.seller_order_id)
            .filter(Delivery.market_id.in_(my_markets),
                    Delivery.method == DeliveryMethod.agent,
                    SellerOrder.status == SellerOrderStatus.ready)
            .order_by(Delivery.id.desc()).limit(100).all())
    items = [serialize_seller_order(db, db.get(SellerOrder, d.seller_order_id),
                                    viewer="seller") for d in rows]
    return {"items": items}


class CodeIn(BaseModel):
    code: str


class FailIn(BaseModel):
    reason: str


@router.post("/deliveries/{seller_order_id}/pick")
def pick(seller_order_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    sub = _get_sub(db, seller_order_id)
    _ensure_agent(db, user, sub.market_id)
    order_service.agent_pick(db, sub, user)
    db.commit()
    return {"ok": True}


@router.post("/deliveries/{seller_order_id}/deliver")
def deliver(seller_order_id: int, payload: CodeIn,
            db: Session = Depends(get_db), user: CurrentUser = None):
    sub = _get_sub(db, seller_order_id)
    _ensure_agent(db, user, sub.market_id)
    order_service.agent_deliver(db, sub, user, code=payload.code)
    db.commit()
    return serialize_seller_order(db, sub, viewer="seller")


@router.post("/deliveries/{seller_order_id}/fail")
def fail(seller_order_id: int, payload: FailIn,
         db: Session = Depends(get_db), user: CurrentUser = None):
    sub = _get_sub(db, seller_order_id)
    _ensure_agent(db, user, sub.market_id)
    order_service.report_delivery_failure(db, sub, user, reason=payload.reason)
    db.commit()
    return {"ok": True}
