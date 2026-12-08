"""API مسیر رشد و ارتقای مرحله‌ای — سطح، شرایط شفاف، درخواست، بررسی فاقد تعارض، توان‌های انتصابی."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.serializers import iso
from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member, require_market_admin
from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (CapabilityGrant, CapabilityKey, PromotionApplication, PromotionStatus,
                        TrainingCompletion, User)
from app.services import progression_service, reputation_service

router = APIRouter(tags=["progression"])


@router.get("/markets/{market_id}/me/progression")
def my_progression(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    """مسیر رشد من: ۵ سطح، سطح فعلی، شروط سطح بعد (شفاف)، درخواست‌ها، آموزش‌ها، توان‌ها."""
    require_active_member(market_id=market_id, db=db, user=user)
    policies = progression_service.ensure_levels(db, market_id)
    level, pol = progression_service.current_level_policy(db, market_id, user.id)
    nxt = None
    for p in policies:
        if p.order_index == pol.order_index + 1:
            nxt = p
    criteria = progression_service.check_criteria(db, market_id, user.id, nxt.level) if nxt else None
    apps = db.query(PromotionApplication).filter(
        PromotionApplication.market_id == market_id,
        PromotionApplication.user_id == user.id).order_by(PromotionApplication.id.desc()).all()
    trainings = db.query(TrainingCompletion).filter(
        TrainingCompletion.market_id == market_id,
        TrainingCompletion.user_id == user.id).all()
    return {
        "level": level, "level_title": pol.title, "capacity": pol.capacity,
        "path": [progression_service.serialize_policy(p) for p in policies],
        "next_level": nxt.level if nxt else None,
        "next_criteria": criteria,
        "applications": [progression_service.serialize_application(a) for a in apps],
        "trainings": [{"course_key": t.course_key, "status": t.status,
                       "completed_at": iso(t.completed_at)} for t in trainings],
        "capabilities": progression_service.my_capabilities(db, market_id, user.id),
        "principle": "امتیاز خوب فقط واجدِ بررسی می‌کند؛ مجوز فعالیت بزرگ‌تر به آموزش، ظرفیت "
                     "عملیاتی، قرارداد و تأیید رسیدگی‌کنندهٔ فاقد تعارض منافع هم نیاز دارد. "
                     "توان‌های پرریسک هرگز با امتیاز فعال نمی‌شوند.",
    }


class ApplyIn(BaseModel):
    target_level: str
    motivation_note: str | None = None


@router.post("/markets/{market_id}/me/progression/apply")
def apply_promotion(market_id: int, payload: ApplyIn, db: Session = Depends(get_db),
                    user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    app = progression_service.apply_promotion(db, market_id, user,
                                              target_level=payload.target_level,
                                              motivation_note=payload.motivation_note)
    db.commit()
    return progression_service.serialize_application(app)


@router.post("/markets/{market_id}/me/progression/applications/{app_id}/withdraw")
def withdraw_application(market_id: int, app_id: int, db: Session = Depends(get_db),
                         user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    app = db.get(PromotionApplication, app_id)
    if app is None or app.user_id != user.id or app.market_id != market_id:
        raise NotFound("درخواست یافت نشد")
    if app.status not in (PromotionStatus.submitted, PromotionStatus.in_review):
        raise Conflict("این درخواست در وضعیت قابل انصراف نیست")
    app.status = PromotionStatus.withdrawn
    db.commit()
    return {"id": app.id, "status": app.status}


@router.get("/markets/{market_id}/me/training")
def training_catalog(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    """کاتالوگ آموزش‌های کوتاه — تکمیل آموزش شرط آمادگی است، جایگزین عملکرد واقعی نیست."""
    require_active_member(market_id=market_id, db=db, user=user)
    mine = {t.course_key: t for t in db.query(TrainingCompletion).filter(
        TrainingCompletion.market_id == market_id,
        TrainingCompletion.user_id == user.id).all()}
    items = []
    for key, title in progression_service.TRAINING_COURSES_FA.items():
        t = mine.get(key)
        items.append({"course_key": key, "title": title,
                      "status": t.status if t else None,
                      "completed_at": iso(t.completed_at) if t else None})
    return {"items": items,
            "note": "وضعیت «اعلام فرد» تا تأیید مسئول در شرایط ارتقا شمرده نمی‌شود."}


@router.post("/markets/{market_id}/me/training/{course_key}/complete")
def complete_training(market_id: int, course_key: str, db: Session = Depends(get_db),
                      user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    if course_key not in progression_service.TRAINING_COURSES_FA:
        raise NotFound("دوره یافت نشد")
    existing = db.query(TrainingCompletion).filter(
        TrainingCompletion.market_id == market_id, TrainingCompletion.user_id == user.id,
        TrainingCompletion.course_key == course_key).first()
    if existing is not None:
        return {"course_key": course_key, "status": existing.status}
    t = TrainingCompletion(market_id=market_id, user_id=user.id, course_key=course_key,
                           status="self_reported")
    db.add(t)
    reputation_service.record_event(db, market_id, user.id, "professional_qualification",
                                    "training", 100, note=f"اعلام تکمیل دورهٔ {course_key} (در انتظار تأیید)")
    db.commit()
    return {"course_key": course_key, "status": t.status}


# ── مدیر برج: رسیدگی به درخواست‌ها، تأیید آموزش، انتصاب/لغو توان، اجرای کنترل تنزل ──

@router.get("/markets/{market_id}/admin/progression/applications")
def admin_applications(market_id: int, status: str | None = None,
                       db: Session = Depends(get_db), user: CurrentUser = None,
                       _a: None = Depends(require_market_admin)):
    q = db.query(PromotionApplication).filter(PromotionApplication.market_id == market_id)
    if status:
        q = q.filter(PromotionApplication.status == status)
    rows = q.order_by(PromotionApplication.id.desc()).limit(200).all()
    return {"items": [progression_service.serialize_application(a) for a in rows]}


class ReviewIn(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
    note: str = Field(min_length=5)
    declared_conflict: bool = False
    conflict_note: str | None = None


@router.post("/markets/{market_id}/admin/progression/applications/{app_id}/review")
def review_application(market_id: int, app_id: int, payload: ReviewIn,
                       db: Session = Depends(get_db), user: CurrentUser = None,
                       _a: None = Depends(require_market_admin)):
    app = db.get(PromotionApplication, app_id)
    if app is None or app.market_id != market_id:
        raise NotFound("درخواست یافت نشد")
    rev = progression_service.review_promotion(db, user, app, decision=payload.decision,
                                               note=payload.note,
                                               declared_conflict=payload.declared_conflict,
                                               conflict_note=payload.conflict_note)
    db.commit()
    return {"id": rev.id, "application_status": app.status}


class VerifyTrainingIn(BaseModel):
    user_id: int
    course_key: str
    certificate_ref: str | None = None


@router.post("/markets/{market_id}/admin/progression/training/verify")
def verify_training(market_id: int, payload: VerifyTrainingIn, db: Session = Depends(get_db),
                    user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    t = db.query(TrainingCompletion).filter(
        TrainingCompletion.market_id == market_id,
        TrainingCompletion.user_id == payload.user_id,
        TrainingCompletion.course_key == payload.course_key).first()
    if t is None:
        raise NotFound("ثبت تکمیل دوره یافت نشد")
    t.status = "verified"
    t.verified_by_id = user.id
    t.verified_at = t.verified_at or now_utc()
    reputation_service.record_event(db, market_id, payload.user_id, "professional_qualification",
                                    "training", 100, note=f"تأیید دورهٔ {payload.course_key}")
    db.commit()
    return {"course_key": t.course_key, "status": t.status}


class GrantIn(BaseModel):
    user_id: int
    capability: str
    appointment_ref: str = Field(min_length=3)
    reason: str = Field(min_length=10)
    days: int | None = None


@router.get("/markets/{market_id}/admin/progression/capabilities")
def list_capabilities(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                      _a: None = Depends(require_market_admin)):
    rows = db.query(CapabilityGrant).filter(
        CapabilityGrant.market_id == market_id).order_by(CapabilityGrant.id.desc()).all()
    return {"items": [{"id": g.id, "user_id": g.user_id, "capability": g.capability,
                       "appointment_ref": g.appointment_ref, "reason": g.reason,
                       "is_active": g.is_active, "expires_at": iso(g.expires_at),
                       "created_at": iso(g.created_at)} for g in rows]}


@router.post("/markets/{market_id}/admin/progression/capabilities")
def grant_capability(market_id: int, payload: GrantIn, db: Session = Depends(get_db),
                     user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    g = progression_service.grant_capability(db, market_id, user, user_id=payload.user_id,
                                             capability=payload.capability,
                                             appointment_ref=payload.appointment_ref,
                                             reason=payload.reason, days=payload.days)
    db.commit()
    return {"id": g.id, "capability": g.capability, "expires_at": iso(g.expires_at)}


class RevokeIn(BaseModel):
    note: str = Field(min_length=5)


@router.post("/markets/{market_id}/admin/progression/capabilities/{grant_id}/revoke")
def revoke_capability(market_id: int, grant_id: int, payload: RevokeIn,
                      db: Session = Depends(get_db), user: CurrentUser = None,
                      _a: None = Depends(require_market_admin)):
    g = db.get(CapabilityGrant, grant_id)
    if g is None or g.market_id != market_id:
        raise NotFound("انتصاب یافت نشد")
    progression_service.revoke_capability(db, user, g, note=payload.note)
    db.commit()
    return {"id": g.id, "is_active": g.is_active}


@router.post("/markets/{market_id}/admin/progression/evaluate-demotion/{user_id}")
def evaluate_demotion(market_id: int, user_id: int, db: Session = Depends(get_db),
                      user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    """اجرای کنترل تنزل (اخطار → فرصت اصلاح → تنزل یک‌سطحی) — در پردازش پس‌زمینه هم اجرا می‌شود."""
    from app.models import ScoreSnapshot
    if db.query(ScoreSnapshot).filter(
            ScoreSnapshot.market_id == market_id,
            ScoreSnapshot.user_id == user_id).count() == 0:
        raise NotFound("امتیازی برای این کاربر وجود ندارد — ابتدا بازمحاسبه انجام شود")
    result = progression_service.evaluate_demotion(db, market_id, user_id)
    db.commit()
    return result
