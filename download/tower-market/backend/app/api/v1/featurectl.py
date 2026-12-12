"""کنترل قابلیت‌ها — قابلیت‌های مؤثر کاربر، محدودیت سراسری ابرمدیر و سیاست نسخه‌دار برج (v1.16).

محدودیت سراسری ابرمدیر بر تنظیم برج مقدم است؛ مدیر برج قابلیت مسدود سراسری را فعال
نمی‌کند. پیش‌نمایش قبل از انتشار، اثر بر عملیات جاری را نشان می‌دهد؛ بازگشت به تنظیم
قبلی با انتشار نسخهٔ جدید انجام می‌شود، نه پاک‌کردن سابقه.
"""
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member, require_market_admin
from app.core.errors import NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (AuditLog, FeatureDefinition, FeatureGlobalConstraint, FeaturePilotEnrollment,
                        FeaturePolicyVersion, FeatureRule, FeatureStatus, PolicyStatus)
from app.services import audit_service, feature_service

router = APIRouter(tags=["feature-control"])


def require_super_admin(user: CurrentUser):
    if not user.is_super_admin:
        raise PermissionDenied("این عملیات نیازمند نقش ابرمدیر سامانه است")
    return user


# ── قابلیت‌های مؤثر برای کاربر ──

@router.get("/me/capabilities")
def my_capabilities(market_id: int, db: Session = Depends(get_db),
                    user: CurrentUser = None):
    """قابلیت‌ها و عملیات مؤثر در برج فعال — کارت‌ها و مسیرهای رابط از همین تغذیه می‌شوند."""
    require_active_member(market_id=market_id, db=db, user=user)
    role = feature_service.user_market_role(db, market_id, user)
    data = feature_service.capabilities_map(db, market_id, role)
    data["templates"] = [{"key": k, "title": v["title"]} for k, v in feature_service.TEMPLATES.items()]
    return data


# ── محدودیت سراسری (ابرمدیر) ──

@router.get("/superadmin/features")
def list_features(db: Session = Depends(get_db), user: CurrentUser = None):
    require_super_admin(user)
    definitions = db.query(FeatureDefinition).order_by(FeatureDefinition.key).all()
    constraints = db.query(FeatureGlobalConstraint).filter(
        FeatureGlobalConstraint.is_active == True,  # noqa: E712
    ).order_by(FeatureGlobalConstraint.id.desc()).all()
    from app.api.v1.serializers import iso
    return {
        "features": [{"key": d.key, "title": d.title, "description": d.description,
                      "ops": d.ops, "is_configurable": d.is_configurable} for d in definitions],
        "constraints": [{"id": c.id, "feature_key": c.feature_key, "status": c.status,
                         "reason": c.reason, "created_at": iso(c.created_at)} for c in constraints],
        "status_fa": feature_service.STATUS_FA,
    }


class ConstraintIn(BaseModel):
    status: str | None = Field(default=None, description="disabled | new_ops_paused | null برای رفع")
    reason: str | None = None
    release_note: str | None = None


@router.put("/superadmin/features/{feature_key}/constraint")
def set_constraint(feature_key: str, payload: ConstraintIn, db: Session = Depends(get_db),
                   user: CurrentUser = None):
    """ثبت/رفع محدودیت سراسری با دلیل — مدیریت قابلیت، مجوز مشاهدهٔ سفارش‌ها یا دادهٔ شخصی نیست."""
    require_super_admin(user)
    if feature_key not in feature_service.FEATURES:
        raise NotFound("قابلیت یافت نشد")
    active = feature_service._global_constraint(db, feature_key)
    if payload.status is None:
        if active is None:
            raise NotFound("محدودیت فعالی برای این قابلیت وجود ندارد")
        active.is_active = False
        active.released_at = now_utc()
        active.released_by_id = user.id
        active.release_note = payload.release_note
        audit_service.log_action(db, action="feature.constraint.release", actor=user,
                                 entity_type="feature", entity_id=None,
                                 after={"feature_key": feature_key,
                                        "release_note": payload.release_note})
        db.commit()
        return {"ok": True, "status": FeatureStatus.active}
    if payload.status not in (FeatureStatus.disabled, FeatureStatus.new_ops_paused):
        raise ValidationError("وضعیت محدودیت سراسری فقط disabled یا new_ops_paused است")
    if not payload.reason or len(payload.reason.strip()) < 3:
        raise ValidationError("ثبت محدودیت سراسری بدون دلیل مجاز نیست")
    if active is not None:
        active.is_active = False
    c = FeatureGlobalConstraint(feature_key=feature_key, status=payload.status,
                                reason=payload.reason.strip(), created_by_id=user.id,
                                created_at=now_utc())
    db.add(c)
    db.flush()
    audit_service.log_action(db, action="feature.constraint.set", actor=user,
                             entity_type="feature", entity_id=c.id,
                             after={"feature_key": feature_key, "status": payload.status,
                                    "reason": payload.reason})
    db.commit()
    return {"ok": True, "constraint_id": c.id, "status": payload.status}


# ── سیاست نسخه‌دار برج (مدیر برج) ──

class RuleIn(BaseModel):
    feature_key: str
    op_key: str
    scope: str
    role: str | None = None
    category_id: int | None = None
    status: str
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    note: str | None = None


class PolicyIn(BaseModel):
    note: str | None = None
    rules: list[RuleIn] = []


def _own_policy(db: Session, market_id: int, version_id: int) -> FeaturePolicyVersion:
    v = db.get(FeaturePolicyVersion, version_id)
    if v is None or v.market_id != market_id:
        raise NotFound("نسخهٔ سیاست یافت نشد")
    return v


@router.get("/markets/{market_id}/admin/feature-policies")
def list_policies(market_id: int, db: Session = Depends(get_db),
                  user: CurrentUser = None, _ra=Depends(require_market_admin)):
    versions = db.query(FeaturePolicyVersion).filter(
        FeaturePolicyVersion.market_id == market_id).order_by(
        FeaturePolicyVersion.version_no.desc()).all()
    from app.api.v1.serializers import iso
    items = []
    for v in versions:
        rules = db.query(FeatureRule).filter(
            FeatureRule.policy_version_id == v.id).all()
        items.append({"id": v.id, "version_no": v.version_no, "status": v.status,
                      "note": v.note, "published_at": iso(v.published_at),
                      "rules": [{"id": r.id, "feature_key": r.feature_key, "op_key": r.op_key,
                                 "scope": r.scope, "role": r.role, "category_id": r.category_id,
                                 "status": r.status, "starts_at": iso(r.starts_at),
                                 "ends_at": iso(r.ends_at), "note": r.note} for r in rules]})
    return {"items": items, "status_fa": feature_service.STATUS_FA}


@router.post("/markets/{market_id}/admin/feature-policies")
def create_policy(market_id: int, payload: PolicyIn, db: Session = Depends(get_db),
                  user: CurrentUser = None, _ra=Depends(require_market_admin)):
    """پیش‌نویس نسخهٔ جدید سیاست — «قبل و بعد» در preview دیده می‌شود."""
    max_no = db.query(FeaturePolicyVersion.version_no).filter(
        FeaturePolicyVersion.market_id == market_id).order_by(
        FeaturePolicyVersion.version_no.desc()).first()
    version = FeaturePolicyVersion(market_id=market_id,
                                   version_no=(max_no[0] if max_no else 0) + 1,
                                   status=PolicyStatus.draft, note=payload.note,
                                   created_by_id=user.id)
    db.add(version)
    db.flush()
    for r in payload.rules:
        feature_service.create_rule(db, version, r.feature_key, r.op_key, r.scope, r.status,
                                    role=r.role, category_id=r.category_id,
                                    starts_at=r.starts_at, ends_at=r.ends_at, note=r.note)
    db.flush()
    db.commit()
    return {"id": version.id, "version_no": version.version_no, "status": version.status}


@router.post("/markets/{market_id}/admin/feature-policies/{version_id}/rules")
def add_rule(market_id: int, version_id: int, payload: RuleIn, db: Session = Depends(get_db),
             user: CurrentUser = None, _ra=Depends(require_market_admin)):
    version = _own_policy(db, market_id, version_id)
    if version.status != PolicyStatus.draft:
        raise ValidationError("فقط نسخهٔ پیش‌نویس قابل ویرایش است؛ بازگشت با انتشار نسخهٔ جدید انجام می‌شود")
    rule = feature_service.create_rule(db, version, payload.feature_key, payload.op_key,
                                       payload.scope, payload.status, role=payload.role,
                                       category_id=payload.category_id,
                                       starts_at=payload.starts_at, ends_at=payload.ends_at,
                                       note=payload.note)
    db.commit()
    return {"id": rule.id}


@router.post("/markets/{market_id}/admin/feature-policies/{version_id}/preview")
def preview_policy(market_id: int, version_id: int, db: Session = Depends(get_db),
                   user: CurrentUser = None, _ra=Depends(require_market_admin)):
    """پیش‌نمایش «قبل و بعد» + اثر بر عملیات جاری، پیش از انتشار."""
    version = _own_policy(db, market_id, version_id)
    rules = db.query(FeatureRule).filter(FeatureRule.policy_version_id == version.id).all()
    changes = []
    for r in rules:
        try:
            before, _ = feature_service.effective_status(db, market_id, r.feature_key, r.op_key,
                                                         role=r.role, category_id=r.category_id)
        except ValidationError:
            before = FeatureStatus.active
        fkey, op_title, _is_new = feature_service.resolve_op(r.op_key)
        changes.append({"feature_key": r.feature_key, "op_key": r.op_key, "op_title": op_title,
                        "scope": r.scope, "role": r.role, "category_id": r.category_id,
                        "before": before, "after": r.status,
                        "before_fa": feature_service.STATUS_FA.get(before, before),
                        "after_fa": feature_service.STATUS_FA.get(r.status, r.status),
                        "note": r.note})
    return {"version": version.version_no, "changes": changes,
            "conflicts": feature_service.find_conflicts(db, version.id),
            "affected": feature_service.affected_live_ops(db, market_id)}


@router.post("/markets/{market_id}/admin/feature-policies/{version_id}/publish")
def publish_policy(market_id: int, version_id: int, db: Session = Depends(get_db),
                   user: CurrentUser = None, _ra=Depends(require_market_admin)):
    version = _own_policy(db, market_id, version_id)
    if version.status == PolicyStatus.published:
        raise ValidationError("این نسخه قبلاً منتشر شده است")
    feature_service.publish_policy(db, version, user.id)
    audit_service.log_action(db, action="feature.policy.publish", market_id=market_id,
                             actor=user, entity_type="feature_policy_version", entity_id=version.id,
                             after={"version_no": version.version_no,
                                    "rules": db.query(FeatureRule).filter(
                                        FeatureRule.policy_version_id == version.id).count()})
    db.commit()
    return {"ok": True, "version_no": version.version_no, "status": version.status}


@router.post("/markets/{market_id}/admin/feature-templates/{template_key}/apply")
def apply_template(market_id: int, template_key: str, db: Session = Depends(get_db),
                   user: CurrentUser = None, _ra=Depends(require_market_admin),
                   category_ids: list[int] | None = None):
    """الگوهای راه‌اندازی — نقطهٔ شروع قابل تنظیم، نه رتبه‌بندی بلوغ اجتماعی."""
    version = feature_service.apply_template(db, market_id, template_key, user.id,
                                             category_ids=category_ids)
    audit_service.log_action(db, action="feature.template.apply", market_id=market_id,
                             actor=user, entity_type="feature_policy_version", entity_id=version.id,
                             after={"template": template_key})
    db.commit()
    return {"id": version.id, "version_no": version.version_no, "template": template_key,
            "message": "پیش‌نویس الگو ساخته شد؛ پس از بازبینی پیش‌نمایش، منتشر کنید"}


@router.get("/markets/{market_id}/admin/feature-pilots")
def list_pilots(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                _ra=Depends(require_market_admin)):
    from app.api.v1.serializers import iso
    rows = db.query(FeaturePilotEnrollment).filter(
        FeaturePilotEnrollment.market_id == market_id).order_by(
        FeaturePilotEnrollment.id.desc()).all()
    return {"items": [{"id": p.id, "feature_key": p.feature_key, "template_key": p.template_key,
                       "starts_at": iso(p.starts_at), "ends_at": iso(p.ends_at),
                       "is_active": p.is_active, "criteria_note": p.criteria_note}
                      for p in rows]}
