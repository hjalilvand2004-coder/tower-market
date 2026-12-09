#!/usr/bin/env python3
"""پچ نسخهٔ ۱٫۱۲ بخش ۲ — superadmin users/auth-logs، alias API، نقش حسابدار، نمایش مستعار."""
BASE = "/home/z/my-project/download/tower-market/backend"

# ───────────────── ۱) superadmin.py — مدیریت کاربران + لاگ ورود/خروج ─────────────────
p = f"{BASE}/app/api/v1/superadmin.py"
src = open(p).read()
src = src.replace('''from app.models import (IntegrationConfig, IntegrationEvent, IntegrationEventStatus, Market,
                        MarketRole, MarketRules, Membership, MembershipStatus, RoleAssignment)
from app.services import integration_service, membership_service
from app.api.v1.serializers import serialize_market''',
'''from app.models import (AuditLog, IntegrationConfig, IntegrationEvent, IntegrationEventStatus,
                        Market, MarketRole, MarketRules, Membership, MembershipStatus,
                        RoleAssignment)
from app.services import audit_service, integration_service, membership_service
from app.api.v1.serializers import serialize_market''')

src += '''

# ── مدیریت کاربران و لاگ احراز هویت — نسخهٔ ۱٫۱۲ ──

class UserStatusIn(BaseModel):
    is_active: bool
    reason: str


@router.get("/users")
def list_users(db: Session = Depends(get_db), user: User = Depends(require_super_admin),
               q: str | None = None, page: int = 1, page_size: int = 30):
    """فهرست همهٔ کاربران سامانه — با نقش‌ها، برج‌ها، آخرین ورود و تعداد ورودها."""
    query = db.query(User)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(User.phone.like(like) | User.full_name.like(like))
    total = query.count()
    users = query.order_by(User.id).offset((page - 1) * page_size).limit(min(page_size, 100)).all()
    uids = [u.id for u in users]
    roles = {}
    if uids:
        for ra in db.query(RoleAssignment).filter(
                RoleAssignment.user_id.in_(uids), RoleAssignment.is_active == True):  # noqa: E712
            roles.setdefault(ra.user_id, []).append(
                {"market_id": ra.market_id, "role": ra.role})
    mems = {}
    if uids:
        for m, mk in db.query(Membership, Market).join(
                Market, Membership.market_id == Market.id).filter(
                Membership.user_id.in_(uids)).all():
            mems.setdefault(m.user_id, []).append(
                {"market_id": m.market_id, "market_name": mk.name, "status": m.status,
                 "alias": m.alias, "full_name": m.full_name})
    logins = {}
    if uids:
        for row in db.query(AuditLog.actor_id, AuditLog.created_at).filter(
                AuditLog.action == "auth.login", AuditLog.actor_id.in_(uids)).order_by(
                AuditLog.id.desc()).all():
            if row[0] not in logins:  # اولین از آخر = آخرین ورود
                logins[row[0]] = row[1]
            logins.setdefault(f"count_{row[0]}", 0)
        counts = db.query(AuditLog.actor_id, AuditLog.id).filter(
            AuditLog.action == "auth.login", AuditLog.actor_id.in_(uids)).all()
        login_count = {}
        for a, _ in counts:
            login_count[a] = login_count.get(a, 0) + 1
    else:
        login_count = {}
    return {"total": total, "items": [{
        "id": u.id, "phone": u.phone, "full_name": u.full_name,
        "is_active": u.is_active, "is_super_admin": u.is_super_admin,
        "roles": roles.get(u.id, []), "memberships": mems.get(u.id, []),
        "last_login": logins[u.id].isoformat() if u.id in logins and isinstance(logins.get(u.id), object) and hasattr(logins.get(u.id), "isoformat") else None,
        "login_count": login_count.get(u.id, 0),
    } for u in users]}


@router.post("/users/{user_id}/status")
def set_user_status(user_id: int, payload: UserStatusIn,
                    db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    """فعال/غیرفعال‌سازی حساب کاربر با دلیل و ممیزی — ابرمدیر خودش را غیرفعال نمی‌کند."""
    target = db.get(User, user_id)
    if target is None:
        raise NotFound("کاربر یافت نشد")
    if target.id == user.id and not payload.is_active:
        raise ValidationError("ابرمدیر نمی‌تواند حساب خودش را غیرفعال کند")
    if len(payload.reason.strip()) < 5:
        raise ValidationError("ثبت دلیل تغییر وضعیت حساب الزامی است")
    before = {"is_active": target.is_active}
    target.is_active = payload.is_active
    audit_service.log_action(db, action="superadmin.user_status", actor=user,
                             entity_type="user", entity_id=target.id, before=before,
                             after={"is_active": payload.is_active, "reason": payload.reason})
    db.commit()
    return {"id": target.id, "is_active": target.is_active}


class AuthLogQuery(BaseModel):
    pass


@router.get("/auth-logs")
def auth_logs(db: Session = Depends(get_db), user: User = Depends(require_super_admin),
              action: str | None = None, q: str | None = None, page: int = 1,
              page_size: int = 50):
    """گزارش لاگ ورود/خروج و تلاش‌های ناموفق — قابل فیلتر با کاربر یا نوع رویداد."""
    query = db.query(AuditLog)
    if action and action != "all":
        query = query.filter(AuditLog.action == action)
    else:
        query = query.filter(AuditLog.action.like("auth.%"))
    if q:
        like = f"%{q.strip()}%"
        uids = [u[0] for u in db.query(User.id).filter(User.phone.like(like) | User.full_name.like(like)).all()]
        query = query.filter((AuditLog.actor_id.in_(uids or [0]))
                             | AuditLog.after.like(f"%{q.strip()}%") if False else AuditLog.actor_id.in_(uids or [0]))
    total = query.count()
    rows = query.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(min(page_size, 200)).all()
    users = {u.id: u for u in db.query(User).filter(
        User.id.in_({r.actor_id for r in rows if r.actor_id} or {0})).all()}
    actions = [a[0] for a in db.query(AuditLog.action).filter(
        AuditLog.action.like("auth.%")).distinct().all()]
    return {"total": total, "actions": sorted(actions), "items": [{
        "id": r.id, "action": r.action,
        "actor_id": r.actor_id,
        "actor_name": users[r.actor_id].full_name if r.actor_id in users and users[r.actor_id].full_name else None,
        "actor_phone": users[r.actor_id].phone if r.actor_id in users else None,
        "detail": r.after, "ip": r.ip, "created_at": r.created_at.isoformat(),
    } for r in rows]}
'''
src = src.replace('''        "last_login": logins[u.id].isoformat() if u.id in logins and isinstance(logins.get(u.id), object) and hasattr(logins.get(u.id), "isoformat") else None,''',
'''        "last_login": logins[u.id].isoformat() if isinstance(logins.get(u.id), object) and hasattr(logins.get(u.id), "isoformat") else None,''')
src = src.replace('''    if q:
        like = f"%{q.strip()}%"
        uids = [u[0] for u in db.query(User.id).filter(User.phone.like(like) | User.full_name.like(like)).all()]
        query = query.filter((AuditLog.actor_id.in_(uids or [0]))
                             | AuditLog.after.like(f"%{q.strip()}%") if False else AuditLog.actor_id.in_(uids or [0]))''',
'''    if q:
        like = f"%{q.strip()}%"
        uids = [u[0] for u in db.query(User.id).filter(
            User.phone.like(like) | User.full_name.like(like)).all()]
        query = query.filter(AuditLog.actor_id.in_(uids or [0]))''')
src = src.replace('''class AuthLogQuery(BaseModel):
    pass


''', '')
open(p, "w").write(src)
print("superadmin.py: users + auth-logs ✓")

# ───────────────── ۲) alias — API ساکن و مدیر + نمایش در سفارش/نظر ─────────────────
p = f"{BASE}/app/services/membership_service.py"
src = open(p).read()
src += '''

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
'''
if "from sqlalchemy import" not in src.split("def ")[0]:
    src = src.replace("from sqlalchemy.orm import Session",
                      "from sqlalchemy import func\nfrom sqlalchemy.orm import Session")
if "from app.core.errors import" not in src:
    src = src.replace("from app.models import", "from app.core.errors import NotFound, ValidationError\nfrom app.models import", 1)
open(p, "w").write(src)
print("membership_service.py: alias + display_name ✓")
print("PATCH-2 DONE")
