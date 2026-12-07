"""پروفایل من، عضویت‌ها و اعلان‌ها."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, PageParams
from app.models import MarketRole, Membership, MembershipStatus, Notification, RoleAssignment, User
from app.services import membership_service, otp_service
from app.api.v1.serializers import iso, serialize_membership, serialize_notification, serialize_user

router = APIRouter(tags=["me"])


@router.get("/me")
def me(user: CurrentUser, db: Session = Depends(get_db)):
    roles = [
        {"market_id": ra.market_id, "role": ra.role}
        for ra in db.query(RoleAssignment).filter(
            RoleAssignment.user_id == user.id, RoleAssignment.is_active == True,  # noqa: E712
        ).all()
    ]
    if user.is_super_admin:
        roles.append({"market_id": None, "role": MarketRole.market_admin})
    return {"user": serialize_user(user, own=True), "roles": roles}


@router.get("/me/memberships")
def my_memberships(user: CurrentUser, db: Session = Depends(get_db)):
    rows = db.query(Membership).filter(Membership.user_id == user.id) \
        .order_by(Membership.id.desc()).all()
    return {"items": [serialize_membership(db, m) for m in rows]}


class MembershipRequestIn(BaseModel):
    full_name: str
    unit_number: str | None = None


@router.post("/markets/{market_id}/membership-requests")
def request_membership(market_id: int, payload: MembershipRequestIn,
                       user: CurrentUser, db: Session = Depends(get_db)):
    market = membership_service.get_market_or_404(db, market_id)
    membership = membership_service.request_membership(
        db, market, user, full_name=payload.full_name, unit_number=payload.unit_number)
    db.commit()
    return serialize_membership(db, membership)


@router.post("/me/membership-requests/by-code")
def request_membership_by_code(payload: MembershipRequestIn, code: str,
                               user: CurrentUser, db: Session = Depends(get_db)):
    """عضویت با کد دعوت/کد عضویت برج."""
    market = membership_service.get_market_by_code(db, code)
    membership = membership_service.request_membership(
        db, market, user, full_name=payload.full_name, unit_number=payload.unit_number)
    db.commit()
    return serialize_membership(db, membership)


@router.get("/me/notifications")
def my_notifications(user: CurrentUser = None, db: Session = Depends(get_db),
                     page: PageParams = None):
    q = db.query(Notification).filter(Notification.user_id == user.id) \
        .order_by(Notification.id.desc())
    total = q.count()
    rows = q.offset(page.offset).limit(page.page_size).all()
    unread = db.query(Notification).filter(
        Notification.user_id == user.id, Notification.read_at.is_(None)).count()
    return {"items": [serialize_notification(n) for n in rows],
            "total": total, "page": page.page, "page_size": page.page_size, "unread": unread}


@router.post("/me/notifications/{notification_id}/read")
def mark_read(notification_id: int, user: CurrentUser, db: Session = Depends(get_db)):
    n = db.get(Notification, notification_id)
    if n is None or n.user_id != user.id:
        from app.core.errors import NotFound
        raise NotFound("اعلان یافت نشد")
    from app.core.security import now_utc
    n.read_at = now_utc()
    db.commit()
    return {"ok": True}


@router.post("/me/notifications/read-all")
def mark_all_read(user: CurrentUser, db: Session = Depends(get_db)):
    from app.core.security import now_utc
    db.query(Notification).filter(
        Notification.user_id == user.id, Notification.read_at.is_(None)
    ).update({"read_at": now_utc()})
    db.commit()
    return {"ok": True}


class AdminPinIn(BaseModel):
    pin: str


@router.post("/me/admin-pin")
def set_admin_pin(payload: AdminPinIn, user: CurrentUser, db: Session = Depends(get_db)):
    """درب‌های مدیر برج/ابرمدیر: PIN دوم برای ورود قوی‌تر."""
    roles = db.query(RoleAssignment).filter(
        RoleAssignment.user_id == user.id,
        RoleAssignment.role == MarketRole.market_admin,
        RoleAssignment.is_active == True,  # noqa: E712
    ).count()
    if not (user.is_super_admin or roles):
        from app.core.errors import PermissionDenied
        raise PermissionDenied("فقط مدیران می‌توانند PIN تنظیم کنند")
    otp_service.set_admin_pin(db, user, payload.pin)
    db.commit()
    return {"ok": True}
