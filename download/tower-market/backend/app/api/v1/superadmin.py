"""ابرمدیر سامانه: مدیریت بازارها، مدیران برج، پیکربندی یکپارچه‌سازی و صف رخدادها."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import CurrentUser, PageParams
from app.models import User
from app.core.errors import NotFound, ValidationError
from app.models import (AuditLog, IntegrationConfig, IntegrationEvent, IntegrationEventStatus,
                        Market, MarketRole, MarketRules, Membership, MembershipStatus,
                        RoleAssignment)
from app.services import audit_service, integration_service, membership_service
from app.api.v1.serializers import serialize_market

router = APIRouter(prefix="/admin", tags=["super-admin"])


def require_super_admin(user: CurrentUser):
    if not user.is_super_admin:
        from app.core.errors import PermissionDenied
        raise PermissionDenied("این عملیات نیازمند نقش ابرمدیر سامانه است")
    return user





@router.get("/markets")
def list_markets(db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    markets = db.query(Market).order_by(Market.id).all()
    out = []
    for m in markets:
        members = db.query(Membership).filter(Membership.market_id == m.id,
                                              Membership.status == MembershipStatus.active).count()
        admins = db.query(RoleAssignment, User).join(User, RoleAssignment.user_id == User.id).filter(
            RoleAssignment.market_id == m.id,
            RoleAssignment.role == MarketRole.market_admin,
            RoleAssignment.is_active == True,  # noqa: E712
        ).all()
        out.append({**serialize_market(m), "active_members": members, "admins": [
            {"id": u.id, "phone": u.phone, "full_name": u.full_name} for _, u in admins
        ]})
    return {"items": out}


class MarketIn(BaseModel):
    name: str
    code: str
    address: str | None = None


@router.post("/markets")
def create_market(payload: MarketIn, db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    exists = db.query(Market).filter(Market.code == payload.code.strip()).first()
    if exists:
        raise ValidationError("این کد بازار قبلاً استفاده شده است")
    market = Market(name=payload.name.strip(), code=payload.code.strip(),
                    address=payload.address, created_by_id=user.id)
    db.add(market)
    db.flush()
    db.add(MarketRules(market_id=market.id))
    db.commit()
    return serialize_market(market)


class MarketAdminIn(BaseModel):
    phone: str


@router.post("/markets/{market_id}/admins")
def assign_market_admin(market_id: int, payload: MarketAdminIn,
                        db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    market = membership_service.get_market_or_404(db, market_id)
    from app.services import otp_service
    admin_user = otp_service.get_or_create_user(db, payload.phone)
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market.id,
        RoleAssignment.user_id == admin_user.id,
        RoleAssignment.role == MarketRole.market_admin,
    ).first()
    if ra is None:
        db.add(RoleAssignment(market_id=market.id, user_id=admin_user.id,
                              role=MarketRole.market_admin, granted_by_id=user.id))
    else:
        ra.is_active = True
    db.commit()
    from app.api.v1.serializers import serialize_user
    return {"ok": True, "admin": serialize_user(admin_user, own=False)}


# ---------------- یکپارچه‌سازی ----------------
@router.get("/integration/configs")
def integration_configs(db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    rows = db.query(IntegrationConfig).all()
    return {"items": [{
        "provider": c.provider, "base_url": c.base_url,
        "api_key_masked": c.api_key_masked, "webhook_secret_set": bool(c.webhook_secret),
        "is_active": c.is_active,
    } for c in rows]}


class IntegrationConfigIn(BaseModel):
    provider: str
    base_url: str | None = None
    api_key: str | None = None
    webhook_secret: str | None = None


@router.put("/integration/configs")
def put_integration_config(payload: IntegrationConfigIn,
                           db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    cfg = db.query(IntegrationConfig).filter(IntegrationConfig.provider == payload.provider).first()
    if cfg is None:
        cfg = IntegrationConfig(provider=payload.provider)
        db.add(cfg)
    if payload.base_url is not None:
        cfg.base_url = payload.base_url
    if payload.api_key:
        cfg.api_key_secret = payload.api_key
        cfg.api_key_masked = f"****{payload.api_key[-4:]}" if len(payload.api_key) >= 4 else "****"
    if payload.webhook_secret:
        cfg.webhook_secret = payload.webhook_secret
    db.commit()
    return {"ok": True}


@router.post("/integration/catalog/sync")
def sync_catalog(db: Session = Depends(get_db), user: User = Depends(require_super_admin),
                 provider: str | None = None):
    count = integration_service.sync_catalog(db, provider)
    db.commit()
    return {"ok": True, "items": count}


@router.get("/integration/events")
def integration_events(db: Session = Depends(get_db), user: User = Depends(require_super_admin),
                       page: PageParams = None, status: str | None = None):
    q = db.query(IntegrationEvent)
    if status:
        q = q.filter(IntegrationEvent.status == status)
    total = q.count()
    rows = q.order_by(IntegrationEvent.id.desc()).offset(page.offset).limit(page.page_size).all()
    return {"items": [{
        "id": e.id, "provider": e.provider, "direction": e.direction, "type": e.event_type,
        "status": e.status, "attempts": e.attempts, "last_error": e.last_error,
        "created_at": e.created_at.isoformat(),
    } for e in rows], "total": total, "page": page.page, "page_size": page.page_size}


@router.get("/integration/reconciliation")
def reconciliation(db: Session = Depends(get_db), user: User = Depends(require_super_admin),
                   provider: str | None = None):
    return integration_service.reconciliation_report(db, provider)


@router.post("/jobs/run-once")
def run_job(payload: dict, db: Session = Depends(get_db), user: User = Depends(require_super_admin)):
    """اجرای دستی jobها (برای cron در تولید): expire_orders | dispatch_outbox"""
    from app.services import order_service
    job = payload.get("job")
    if job == "expire_orders":
        count = order_service.expire_unpaid_orders(db)
        db.commit()
        return {"job": job, "expired": count}
    if job == "dispatch_outbox":
        result = integration_service.dispatch_outbox(db)
        db.commit()
        return {"job": job, **result}
    raise ValidationError("job نامعتبر؛ گزینه‌ها: expire_orders | dispatch_outbox")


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
        "last_login": logins[u.id].isoformat() if isinstance(logins.get(u.id), object) and hasattr(logins.get(u.id), "isoformat") else None,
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
        uids = [u[0] for u in db.query(User.id).filter(
            User.phone.like(like) | User.full_name.like(like)).all()]
        query = query.filter(AuditLog.actor_id.in_(uids or [0]))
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
