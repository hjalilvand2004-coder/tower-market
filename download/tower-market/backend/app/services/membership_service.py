"""عضویت برج‌محور: درخواست، تأیید/رد، تعلیق، خاتمه — خروج عضو دسترسی را قطع ولی سوابق را نگه می‌دارد."""
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, ValidationError
from app.core.security import now_utc
from app.models import (Market, MarketRole, Membership, MembershipStatus, RoleAssignment, Unit, User)
from app.services import audit_service, notification_service


def get_market_or_404(db: Session, market_id: int) -> Market:
    market = db.get(Market, market_id)
    if market is None or not market.is_active:
        raise NotFound("بازار یافت نشد")
    return market


def get_market_by_code(db: Session, code: str) -> Market:
    market = db.query(Market).filter(Market.code == code.strip()).first()
    if market is None or not market.is_active:
        raise NotFound("کد برج معتبر نیست")
    return market


def request_membership(db: Session, market: Market, user: User,
                       *, full_name: str, unit_number: str | None = None) -> Membership:
    existing = db.query(Membership).filter(
        Membership.market_id == market.id, Membership.user_id == user.id).first()
    if existing is not None:
        if existing.status == MembershipStatus.pending:
            raise Conflict("درخواست عضویت شما در حال بررسی است")
        if existing.status == MembershipStatus.active:
            raise Conflict("شما از قبل عضو این بازار هستید")
        # rejected/suspended/terminated → اجازهٔ درخواست مجدد
        existing.status = MembershipStatus.pending
        existing.full_name = full_name
        existing.requested_at = now_utc()
        existing.decided_at = None
        existing.note = None
        db.flush()
        membership = existing
    else:
        if not full_name or len(full_name) < 3:
            raise ValidationError("نام و نام خانوادگی را کامل وارد کنید")
        membership = Membership(
            market_id=market.id,
            user_id=user.id,
            full_name=full_name,
            requested_at=now_utc(),
        )
        if unit_number:
            unit = db.query(Unit).filter(
                Unit.market_id == market.id, Unit.unit_number == unit_number.strip()).first()
            if unit is None:
                unit = Unit(market_id=market.id, unit_number=unit_number.strip())
                db.flush()
            membership.unit_id = unit.id
        db.add(membership)
        db.flush()

    if user.full_name is None:
        user.full_name = full_name

    notification_service.notify_market_admins(
        db, market.id,
        type="membership.requested",
        title="درخواست عضویت جدید",
        body=f"«{full_name}» درخواست عضویت در {market.name} را ثبت کرد.",
        payload={"membership_id": membership.id},
    )
    audit_service.log_action(
        db, action="membership.request", market_id=market.id, actor=user,
        entity_type="membership", entity_id=membership.id, after={"status": membership.status},
    )
    return membership


def decide_membership(db: Session, membership: Membership, admin: User, *, approve: bool,
                      note: str | None = None) -> Membership:
    if membership.status != MembershipStatus.pending:
        raise Conflict("این درخواست در وضعیت بررسی نیست")
    membership.status = MembershipStatus.active if approve else MembershipStatus.rejected
    membership.decided_at = now_utc()
    membership.decided_by_id = admin.id
    membership.note = note

    if approve:
        _grant_role(db, membership.market_id, membership.user_id, MarketRole.buyer, admin.id)

    notification_service.notify(
        db, membership.user_id,
        type=f"membership.{'approved' if approve else 'rejected'}",
        title="تأیید عضویت" if approve else "رد درخواست عضویت",
        body="عضویت شما فعال شد؛ به بازار خوش آمدید." if approve else
             (f"درخواست شما رد شد. {note or ''}"),
        market_id=membership.market_id,
    )
    audit_service.log_action(
        db, action=f"membership.{'approve' if approve else 'reject'}",
        market_id=membership.market_id, actor=admin, actor_role="market_admin",
        entity_type="membership", entity_id=membership.id,
        after={"status": membership.status},
    )
    return membership


def set_membership_status(db: Session, membership: Membership, admin: User, *,
                          new_status: MembershipStatus) -> Membership:
    if membership.status == new_status:
        raise Conflict("وضعیت قبلاً همین است")
    membership.status = new_status
    membership.decided_at = now_utc()
    membership.decided_by_id = admin.id

    # خروج/تعلیق: دسترسی‌های نقش در بازار غیرفعال ولی سوابق حفظ می‌شود
    deactivate = new_status in (MembershipStatus.suspended, MembershipStatus.terminated)
    db.query(RoleAssignment).filter(
        RoleAssignment.market_id == membership.market_id,
        RoleAssignment.user_id == membership.user_id,
    ).update({"is_active": not deactivate})

    notification_service.notify(
        db, membership.user_id,
        type=f"membership.{new_status}",
        title="تعلیق عضویت" if new_status == MembershipStatus.suspended else "خاتمهٔ عضویت",
        body="دسترسی شما به بازار تا اطلاع بعد متوقف شد. سوابق سفارش‌ها و تسویه حفظ می‌شود.",
        market_id=membership.market_id,
    )
    audit_service.log_action(
        db, action=f"membership.{new_status}", market_id=membership.market_id, actor=admin,
        actor_role="market_admin", entity_type="membership", entity_id=membership.id,
        after={"status": new_status},
    )
    return membership


def _grant_role(db: Session, market_id: int, user_id: int, role: MarketRole, granted_by: int) -> None:
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id,
        RoleAssignment.user_id == user_id,
        RoleAssignment.role == role,
    ).first()
    if ra is None:
        db.add(RoleAssignment(market_id=market_id, user_id=user_id, role=role,
                              granted_by_id=granted_by, created_at=now_utc()))
    else:
        ra.is_active = True
    db.flush()


# ── اسم مستعار در خرید و فروش — نسخهٔ ۱٫۱۲ ──

def _normalize_alias(db: Session, market_id: int, alias: str, exclude_user_id: int | None) -> str:
    """پاکسازی و یکتایی اسم مستعار در هر برج."""
    alias = (alias or "").strip()
    if len(alias) < 2 or len(alias) > 40:
        raise ValidationError("اسم مستعار باید بین ۲ تا ۴۰ نویسه باشد")
    q = db.query(Membership).filter(
        Membership.market_id == market_id,
        Membership.status == MembershipStatus.active,
        func.lower(Membership.alias) == alias.lower())
    if exclude_user_id is not None:
        q = q.filter(Membership.user_id != exclude_user_id)
    if q.first() is not None:
        raise ValidationError("این اسم مستعار در این برج قبلاً گرفته شده است")
    return alias


def set_alias(db: Session, market_id: int, *, user_id: int, alias: str,
              actor: User | None = None, ip: str | None = None) -> Membership:
    """تعریف اسم مستعار ساکن — خود ساکن یا مدیر برج؛ در خرید و فروش به‌جای نام واقعی نمایش داده می‌شود."""
    m = db.query(Membership).filter(
        Membership.market_id == market_id, Membership.user_id == user_id,
        Membership.status == MembershipStatus.active).first()
    if m is None:
        raise NotFound("عضویت فعالی در این برج ندارید")
    before = {"alias": m.alias}
    m.alias = _normalize_alias(db, market_id, alias, exclude_user_id=user_id)
    audit_service.log_action(
        db, action="membership.alias_set", market_id=market_id, actor=actor,
        actor_role="self" if actor and actor.id == user_id else "market_admin",
        entity_type="membership", entity_id=m.id, before=before,
        after={"alias": m.alias}, ip=ip)
    db.flush()
    return m


def display_name(db: Session, market_id: int, user_id: int | None) -> str:
    """نام نمایشی در فرایند خرید و فروش: اسم مستعار ← نام کامل ← کاربر ####."""
    if user_id is None:
        return "ساکن برج"
    m = db.query(Membership).filter(
        Membership.market_id == market_id, Membership.user_id == user_id).first()
    if m is not None and m.alias:
        return m.alias
    u = db.get(User, user_id)
    if u is None:
        return "ساکن برج"
    return u.full_name or f"کاربر {u.phone[-4:] if u.phone else ''}"
