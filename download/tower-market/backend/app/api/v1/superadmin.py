"""ابرمدیر سامانه: مدیریت بازارها، مدیران برج، پیکربندی یکپارچه‌سازی و صف رخدادها."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import CurrentUser, PageParams
from app.models import User
from app.core.errors import NotFound, ValidationError
from app.models import (IntegrationConfig, IntegrationEvent, IntegrationEventStatus, Market,
                        MarketRole, MarketRules, Membership, MembershipStatus, RoleAssignment)
from app.services import integration_service, membership_service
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
