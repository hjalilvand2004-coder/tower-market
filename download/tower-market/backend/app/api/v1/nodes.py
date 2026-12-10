"""پنل عملیات گره (فروشگاه برج) — اپراتور فقط صف‌های گرهٔ خودش را می‌بیند.

صف‌های کاربردی سند: «دریافت»، «آماده تحویل»، «مغایرت» و «عودت» — به‌جای داشبورد پرنمودار.
تحویل با کد محدود به همان مرسوله/گروه است و ثبت کد یعنی دریافت، نه تأیید سلامت کالا.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser
from app.core.errors import Conflict, NotFound
from app.models import (CustodyPosition, CustodyEvent, FulfillmentGroup, FulfillmentNode,
                        GroupStatus, MovementStatus, NodeOperator, StockMovement)
from app.services import fulfillment_service
from app.api.v1.serializers import serialize_fulfillment_group

router = APIRouter(prefix="/nodes", tags=["nodes"])


def _get_node(db: Session, node_id: int) -> FulfillmentNode:
    node = db.get(FulfillmentNode, node_id)
    if node is None:
        raise NotFound("گره یافت نشد")
    return node


def _require_operator(db: Session, node: FulfillmentNode, user) -> None:
    fulfillment_service.ensure_node_operator(db, node, user)


@router.get("/mine")
def my_nodes(db: Session = Depends(get_db), user: CurrentUser = None):
    """گره‌هایی که کاربر اپراتور آن‌هاست — با شمارش صف‌ها."""
    rows = db.query(FulfillmentNode, NodeOperator).join(
        NodeOperator, NodeOperator.node_id == FulfillmentNode.id).filter(
        NodeOperator.user_id == user.id, NodeOperator.is_active == True,  # noqa: E712
        FulfillmentNode.is_active == True,  # noqa: E712
    ).all()
    items = []
    for node, _op in rows:
        items.append({
            "id": node.id, "market_id": node.market_id, "name": node.name,
            "location_text": node.location_text,
            "queue_counts": {
                "receive": db.query(StockMovement).filter(
                    StockMovement.node_id == node.id,
                    StockMovement.status == MovementStatus.in_transit).count(),
                "ready": db.query(FulfillmentGroup).filter(
                    FulfillmentGroup.node_id == node.id,
                    FulfillmentGroup.status == GroupStatus.ready).count(),
                "in_progress": db.query(FulfillmentGroup).filter(
                    FulfillmentGroup.node_id == node.id,
                    FulfillmentGroup.status.in_([GroupStatus.pending, GroupStatus.preparing])).count(),
            },
        })
    return {"items": items}


def _node_group(db: Session, node_id: int, group_id: int) -> FulfillmentGroup:
    g = db.get(FulfillmentGroup, group_id)
    if g is None or g.node_id != node_id:
        raise NotFound("گروه اجرا برای این گره یافت نشد")
    return g


@router.get("/{node_id}/groups")
def node_groups(node_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                status: str | None = None):
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    q = db.query(FulfillmentGroup).filter(FulfillmentGroup.node_id == node_id)
    if status:
        q = q.filter(FulfillmentGroup.status == status)
    rows = q.order_by(FulfillmentGroup.id.desc()).limit(100).all()
    return {"items": [serialize_fulfillment_group(db, g, viewer="seller") for g in rows]}


@router.post("/{node_id}/groups/{group_id}/ready")
def group_ready(node_id: int, group_id: int,
                db: Session = Depends(get_db), user: CurrentUser = None):
    """نوبت اول: ورود به آماده‌سازی؛ نوبت دوم: آمادهٔ دریافت + صدور کد مخصوص همین گروه."""
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    group = _node_group(db, node_id, group_id)
    fulfillment_service.group_ready(db, group, user)
    db.commit()
    return serialize_fulfillment_group(db, group, viewer="seller")


class DeliverIn(BaseModel):
    code: str


@router.post("/{node_id}/groups/{group_id}/deliver")
def group_deliver(node_id: int, group_id: int, payload: DeliverIn,
                  db: Session = Depends(get_db), user: CurrentUser = None):
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    group = _node_group(db, node_id, group_id)
    fulfillment_service.confirm_group_delivery(db, group, code=payload.code, actor=user)
    db.commit()
    return serialize_fulfillment_group(db, group, viewer="seller")


class FailIn(BaseModel):
    reason: str


@router.post("/{node_id}/groups/{group_id}/fail")
def group_fail(node_id: int, group_id: int, payload: FailIn,
               db: Session = Depends(get_db), user: CurrentUser = None):
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    group = _node_group(db, node_id, group_id)
    fulfillment_service.report_group_failure(db, group, user, reason=payload.reason)
    db.commit()
    return serialize_fulfillment_group(db, group, viewer="seller")


@router.get("/{node_id}/movements")
def node_movements(node_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                   status: str = "in_transit"):
    """صف دریافت گره — ارسال‌های در راه یا تاریخچه."""
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    rows = db.query(StockMovement).filter(
        StockMovement.node_id == node_id, StockMovement.status == status) \
        .order_by(StockMovement.id.desc()).limit(100).all()
    return {"items": [_serialize_movement(m) for m in rows]}


class ConfirmIn(BaseModel):
    qty_received: int = Field(ge=0)
    note: str | None = None


@router.post("/{node_id}/movements/{movement_id}/confirm")
def confirm_receive(node_id: int, movement_id: int, payload: ConfirmIn,
                    db: Session = Depends(get_db), user: CurrentUser = None):
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    movement = db.get(StockMovement, movement_id)
    if movement is None or movement.node_id != node_id:
        raise NotFound("ارسال برای این گره یافت نشد")
    fulfillment_service.confirm_receipt(db, movement, user,
                                        qty_received=payload.qty_received, note=payload.note)
    db.commit()
    return _serialize_movement(movement)


class RejectIn(BaseModel):
    note: str | None = None


@router.post("/{node_id}/movements/{movement_id}/reject")
def reject_receive(node_id: int, movement_id: int, payload: RejectIn,
                   db: Session = Depends(get_db), user: CurrentUser = None):
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    movement = db.get(StockMovement, movement_id)
    if movement is None or movement.node_id != node_id:
        raise NotFound("ارسال برای این گره یافت نشد")
    fulfillment_service.reject_receipt(db, movement, user, note=payload.note)
    db.commit()
    return _serialize_movement(movement)


@router.get("/{node_id}/stock")
def node_stock(node_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    """موجودی نزد گره به تفکیک مالک × قلم — مالکیت همیشه فروشنده است."""
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    rows = db.query(CustodyPosition).filter(CustodyPosition.node_id == node_id) \
        .order_by(CustodyPosition.id.desc()).limit(200).all()
    events = db.query(CustodyEvent).filter(CustodyEvent.node_id == node_id) \
        .order_by(CustodyEvent.id.desc()).limit(30).all()
    return {
        "positions": [{
            "id": p.id, "offer_id": p.offer_id,
            "owner_seller_profile_id": p.owner_seller_profile_id,
            "qty": p.qty, "quarantined_qty": p.quarantined_qty,
        } for p in rows],
        "recent_events": [{
            "id": e.id, "event_type": e.event_type, "qty": e.qty,
            "owner_seller_profile_id": e.owner_seller_profile_id,
            "offer_id": e.offer_id, "note": e.note,
            "created_at": e.created_at.isoformat(),
        } for e in events],
    }


class ReturnIn(BaseModel):
    qty: int = Field(ge=1)
    note: str | None = None


@router.post("/{node_id}/stock/{position_id}/return")
def stock_return(node_id: int, position_id: int, payload: ReturnIn,
                 db: Session = Depends(get_db), user: CurrentUser = None):
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    pos = db.get(CustodyPosition, position_id)
    if pos is None or pos.node_id != node_id:
        raise NotFound("موقعیت نگهداری یافت نشد")
    fulfillment_service.return_to_seller(db, pos, user, qty=payload.qty, note=payload.note)
    db.commit()
    return {"ok": True}


class CountIn(BaseModel):
    counted_qty: int = Field(ge=0)
    note: str | None = None


@router.post("/{node_id}/stock/{position_id}/count")
def stock_count(node_id: int, position_id: int, payload: CountIn,
                db: Session = Depends(get_db), user: CurrentUser = None):
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    pos = db.get(CustodyPosition, position_id)
    if pos is None or pos.node_id != node_id:
        raise NotFound("موقعیت نگهداری یافت نشد")
    ev = fulfillment_service.count_position(db, pos, user,
                                            counted_qty=payload.counted_qty, note=payload.note)
    db.commit()
    return {"id": ev.id, "qty": ev.qty, "position_qty_after": ev.position_qty_after}


class QuarantineIn(BaseModel):
    qty: int = Field(ge=1)
    note: str | None = None
    release: bool = False


@router.post("/{node_id}/stock/{position_id}/quarantine")
def stock_quarantine(node_id: int, position_id: int, payload: QuarantineIn,
                     db: Session = Depends(get_db), user: CurrentUser = None):
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    pos = db.get(CustodyPosition, position_id)
    if pos is None or pos.node_id != node_id:
        raise NotFound("موقعیت نگهداری یافت نشد")
    ev = fulfillment_service.quarantine(db, pos, user, qty=payload.qty, note=payload.note,
                                        release=payload.release)
    db.commit()
    return {"id": ev.id, "event_type": ev.event_type,
            "qty": pos.qty, "quarantined_qty": pos.quarantined_qty}


def _serialize_movement(m: StockMovement) -> dict:
    return {
        "id": m.id, "offer_id": m.offer_id,
        "owner_seller_profile_id": m.owner_seller_profile_id,
        "node_id": m.node_id, "type": m.type, "qty": m.qty,
        "qty_confirmed": m.qty_confirmed, "shortage_qty": m.shortage_qty,
        "status": m.status, "batch_ref": m.batch_ref, "note": m.note,
        "received_at": m.received_at.isoformat() if m.received_at else None,
        "created_at": m.created_at.isoformat(),
    }
