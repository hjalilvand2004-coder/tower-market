"""پنل عملیات گره (فروشگاه برج) — اپراتور فقط صف‌های گرهٔ خودش را می‌بیند.

صف‌های کاربردی سند: «دریافت»، «آماده تحویل»، «مغایرت» و «عودت» — به‌جای داشبورد پرنمودار.
تحویل با کد محدود به همان مرسوله/گروه است و ثبت کد یعنی دریافت، نه تأیید سلامت کالا.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser
from app.core.errors import Conflict, NotFound, ValidationError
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


# ────────────────────────────── بازه‌های دریافت با ظرفیت واقعی (v1.15)
class WindowIn(BaseModel):
    starts_at: str   # ISO 8601 — مثال: 2026-12-12T18:00:00
    ends_at: str
    capacity: int = Field(ge=1)
    note: str | None = None


@router.get("/{node_id}/windows")
def list_windows(node_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                 include_past: bool = False):
    """فهرست بازه‌های دریافت برای اپراتور — با ظرفیت آزاد هر بازه."""
    from app.core.security import now_utc
    from datetime import datetime
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    items = fulfillment_service.windows_all(db, node_id, include_past=include_past)
    return {"items": items, "now": now_utc().isoformat(),
            "server_now_epoch": int(datetime.timestamp(now_utc()))}


@router.post("/{node_id}/windows")
def create_window(node_id: int, payload: WindowIn, db: Session = Depends(get_db),
                  user: CurrentUser = None):
    """تعریف بازهٔ دریافت — وعدهٔ تحویل بر پایهٔ ظرفیت واقعی، نه صرفاً فعال بودن گره."""
    from datetime import datetime
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    try:
        starts = datetime.fromisoformat(payload.starts_at)
        ends = datetime.fromisoformat(payload.ends_at)
    except ValueError:
        raise ValidationError("قالب زمان بازه صحیح نیست؛ ISO 8601 لازم است")
    window = fulfillment_service.create_window(db, node, user, starts_at=starts,
                                               ends_at=ends, capacity=payload.capacity,
                                               note=payload.note)
    db.commit()
    return fulfillment_service.serialize_window(window, window.capacity)


class WindowPatchIn(BaseModel):
    capacity: int | None = Field(default=None, ge=1)
    is_active: bool | None = None
    note: str | None = None


@router.patch("/{node_id}/windows/{window_id}")
def patch_window(node_id: int, window_id: int, payload: WindowPatchIn,
                 db: Session = Depends(get_db), user: CurrentUser = None):
    """اصلاح ظرفیت/فعال‌سازی — غیرفعال‌سازی، رزروهای باز را آزاد می‌کند."""
    from app.models import NodePickupWindow
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    window = db.get(NodePickupWindow, window_id)
    if window is None or window.node_id != node_id:
        raise NotFound("بازه یافت نشد")
    data = payload.model_dump(exclude_none=True)
    fulfillment_service.update_window(db, window, user, data)
    db.commit()
    from app.services.fulfillment_service import _capacity_left
    return fulfillment_service.serialize_window(window, _capacity_left(db, window))


@router.get("/{node_id}/queues")
def node_queues(node_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    """چهار صف عملیاتی موبایل‌پسند: در انتظار دریافت، آماده تحویل، مانده بیش از مهلت، مغایرت."""
    from app.core.security import now_utc
    from app.models import Order, OrderItem, SellerOrder
    node = _get_node(db, node_id)
    _require_operator(db, node, user)
    now = now_utc()
    in_transit = db.query(StockMovement).filter(
        StockMovement.node_id == node_id,
        StockMovement.status == MovementStatus.in_transit).order_by(StockMovement.id).all()
    ready_groups = db.query(FulfillmentGroup).filter(
        FulfillmentGroup.node_id == node_id,
        FulfillmentGroup.status == GroupStatus.ready).order_by(FulfillmentGroup.due_at).all()
    overdue_groups = db.query(FulfillmentGroup).filter(
        FulfillmentGroup.node_id == node_id,
        FulfillmentGroup.status.in_([GroupStatus.pending, GroupStatus.preparing]),
        FulfillmentGroup.due_at.isnot(None),
        FulfillmentGroup.due_at < now).order_by(FulfillmentGroup.due_at).all()
    events = db.query(CustodyEvent).filter(
        CustodyEvent.node_id == node_id,
        CustodyEvent.event_type.in_(["shortage", "count"])).order_by(
        CustodyEvent.id.desc()).limit(50).all()

    def _group_row(g: FulfillmentGroup) -> dict:
        from app.models import FulfillmentItem, Order, OrderItem, SellerOrder
        sub = db.get(SellerOrder, g.seller_order_id)
        order = db.get(Order, sub.order_id) if sub else None
        item = db.query(OrderItem).join(
            FulfillmentItem, FulfillmentItem.order_item_id == OrderItem.id).filter(
            FulfillmentItem.group_id == g.id).first()
        return {
            "group_id": g.id, "sub_number": sub.sub_number if sub else None,
            "order_number": order.order_number if order else None,
            "first_item_title": item.title if item else None,
            "status": g.status, "due_at": (g.due_at.isoformat() if g.due_at else None),
            "window": fulfillment_service.serialize_group_window(db, g),
        }

    return {
        "awaiting_receive": [_serialize_movement(m) for m in in_transit],
        "ready_for_handover": [_group_row(g) for g in ready_groups],
        "overdue": [_group_row(g) for g in overdue_groups],
        "discrepancies": [{
            "id": e.id, "event_type": e.event_type, "qty": e.qty,
            "offer_id": e.offer_id, "owner_seller_profile_id": e.owner_seller_profile_id,
            "note": e.note, "created_at": e.created_at.isoformat(),
        } for e in events],
    }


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
