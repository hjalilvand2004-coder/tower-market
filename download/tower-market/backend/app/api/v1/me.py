"""پروفایل من، عضویت‌ها و اعلان‌ها."""
from fastapi import APIRouter, Request, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, PageParams, require_active_member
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


@router.get("/me/dashboard")
def my_dashboard(user: CurrentUser, db: Session = Depends(get_db),
                 market_id: int | None = None):
    """داشبورد خوش‌آمد — آمار واقعی نقش‌محور برای صفحهٔ اول پس از لاگین (v1.14)."""
    from app.services import dashboard_service
    return dashboard_service.build_dashboard(db, user, market_id=market_id)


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
    """اعلان‌های رسیده — ردیف‌های موکول‌شده به پایان ساعات سکوت هنوز نمایش داده نمی‌شوند (v1.15)."""
    from app.core.security import now_utc
    now = now_utc()
    delivered = (Notification.deliver_after.is_(None)) | (Notification.deliver_after <= now)
    q = db.query(Notification).filter(Notification.user_id == user.id, delivered) \
        .order_by(Notification.id.desc())
    total = q.count()
    rows = q.offset(page.offset).limit(page.page_size).all()
    unread = db.query(Notification).filter(
        Notification.user_id == user.id, Notification.read_at.is_(None), delivered).count()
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


class AliasIn(BaseModel):
    alias: str


@router.patch("/markets/{market_id}/me/alias")
def set_my_alias(market_id: int, payload: AliasIn, request: Request,
                 db: Session = Depends(get_db), user: CurrentUser = None):
    """تعریف اسم مستعار من در این برج — به‌جای نام واقعی در خرید و فروش نمایش داده می‌شود."""
    require_active_member(market_id=market_id, db=db, user=user)
    ip = request.client.host if request.client else None
    m = membership_service.set_alias(db, market_id, user_id=user.id, alias=payload.alias,
                                     actor=user, ip=ip)
    db.commit()
    return {"market_id": market_id, "alias": m.alias, "full_name": user.full_name}
