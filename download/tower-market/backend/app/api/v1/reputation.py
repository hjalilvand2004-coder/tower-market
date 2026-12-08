"""API اعتبار چندبعدی — امتیاز خود، توضیح، روند، اعتراض؛ نشان عمومی فقط نشان است نه عدد."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.serializers import iso
from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member, require_market_admin
from app.core.errors import NotFound, ValidationError
from app.models import (CapabilityKey, PerformanceEvent, ReputationDimension, ScoreAppeal,
                        ScoreStatus, User)
from app.services import progression_service, reputation_service

router = APIRouter(tags=["reputation"])

DIMENSION_LABELS_FA = {
    ReputationDimension.sales_performance: "عملکرد فروشندگی",
    ReputationDimension.purchase_performance: "عملکرد خرید",
    ReputationDimension.executive_cooperation: "همکاری اجرایی",
    ReputationDimension.collective_participation: "مشارکت جمعی",
    ReputationDimension.professional_qualification: "صلاحیت تخصصی",
}


@router.get("/markets/{market_id}/me/reputation")
def my_reputation(market_id: int, refresh: bool = False, db: Session = Depends(get_db),
                  user: CurrentUser = None):
    """پروفایل اعتبار چندبعدی خودم — امتیاز هر بُعد، تعداد نمونه، بازه، روند، عوامل و استثناها."""
    require_active_member(market_id=market_id, db=db, user=user)
    snaps = reputation_service.latest_snapshots(db, market_id, user.id)
    if refresh or not snaps:
        snaps = reputation_service.refresh_all_dimensions(db, market_id, user.id)
    items = [reputation_service.serialize_snapshot(s) for s in snaps]
    for it in items:
        it["dimension_label"] = DIMENSION_LABELS_FA.get(it["dimension"], it["dimension"])
    level, _ = progression_service.current_level_policy(db, market_id, user.id)
    return {
        "dimensions": items,
        "principle": "اعتبارِ سامانه معیار ارزش اجتماعی یا «خوب بودن» شما نیست و بر حق سکونت، "
                     "حق شرکت در نظرسنجی، اعتبار شکایت، وزن رأی یا دسترسی به اطلاعات خصوصی "
                     "سایر ساکنان اثری ندارد.",
        "seller_level": level,
        "fraud_review_flags": reputation_service.fraud_review_flags(db, market_id, user.id),
        "capabilities": progression_service.my_capabilities(db, market_id, user.id),
    }


@router.get("/markets/{market_id}/me/reputation/appeals")
def my_appeals(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    rows = db.query(ScoreAppeal).filter(
        ScoreAppeal.market_id == market_id, ScoreAppeal.user_id == user.id,
    ).order_by(ScoreAppeal.id.desc()).all()
    return {"items": [{"id": a.id, "body": a.body, "status": a.status,
                       "resolution_note": a.resolution_note,
                       "snapshot_id": a.snapshot_id, "event_id": a.event_id,
                       "created_at": iso(a.created_at),
                       "reviewed_at": iso(a.reviewed_at)} for a in rows]}


class AppealIn(BaseModel):
    body: str = Field(min_length=20, max_length=2000)
    snapshot_id: int | None = None
    event_id: int | None = None


@router.post("/markets/{market_id}/me/reputation/appeals")
def create_appeal(market_id: int, payload: AppealIn, db: Session = Depends(get_db),
                  user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    a = reputation_service.create_appeal(db, market_id, user, body=payload.body,
                                         snapshot_id=payload.snapshot_id,
                                         event_id=payload.event_id)
    db.commit()
    return {"id": a.id, "status": a.status}


@router.get("/markets/{market_id}/reputation/policies")
def reputation_policies(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    """شفافیت قواعد: وزن‌ها، بازه، حد دادهٔ ناکافی — برای هر بُعد."""
    require_active_member(market_id=market_id, db=db, user=user)
    items = []
    for dim in reputation_service.DIMENSIONS:
        p = reputation_service.active_policy(db, market_id, dim)
        items.append({"dimension": dim, "dimension_label": DIMENSION_LABELS_FA.get(dim, dim),
                      "version_label": p.version_label, "weights": p.weights,
                      "window_days": p.window_days, "min_samples": p.min_samples,
                      "recency_half_life_days": p.recency_half_life_days,
                      "title": p.title})
    return {"items": items,
            "note": "وزن‌ها نسخهٔ پیشنهادی اولیه‌اند و پس از پایلوت با شناخت حجم بازار تنظیم می‌شوند."}


# ── نمای عمومی فروشگاه: فقط نشان‌های معتبر + سطح — نه عدد امتیاز و نه جدول رتبه‌بندی ──

@router.get("/markets/{market_id}/users/{seller_user_id}/badges")
def public_badges(market_id: int, seller_user_id: int, db: Session = Depends(get_db),
                 user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    snaps = reputation_service.latest_snapshots(db, market_id, seller_user_id)
    badges = []
    for s in snaps:
        for b in (s.badges or []):
            badges.append(b)
    level, pol = progression_service.current_level_policy(db, market_id, seller_user_id)
    badges.append({"badge": pol.badge_label,
                   "meaning": "سطح فروشندگی بر پایهٔ عملکرد مرتبط و قابل اثبات تعیین می‌شود؛ "
                              "امتیاز عددی عمومی نیست."})
    return {"badges": badges, "seller_level": level,
            "privacy_note": "امتیاز عددی و جزئیات عملکرد فردی عمومی نیست؛ فقط نشان‌های معتبر با حدود معنای شفاف نمایش داده می‌شود."}


# ── مدیر: صف اعتراض‌ها، رویدادها، رویداد دستی (با مجوز) ──

@router.get("/markets/{market_id}/admin/reputation/appeals")
def appeals_queue(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                  _a: None = Depends(require_market_admin)):
    rows = db.query(ScoreAppeal).filter(
        ScoreAppeal.market_id == market_id).order_by(ScoreAppeal.id.desc()).limit(200).all()
    return {"items": [{"id": a.id, "user_id": a.user_id, "body": a.body, "status": a.status,
                       "snapshot_id": a.snapshot_id, "event_id": a.event_id,
                       "resolution_note": a.resolution_note,
                       "created_at": iso(a.created_at)} for a in rows]}


class AppealDecisionIn(BaseModel):
    decision: str = Field(pattern="^(accepted|rejected)$")
    note: str = Field(min_length=5)
    exclude_event_ids: list[int] | None = None


@router.post("/markets/{market_id}/admin/reputation/appeals/{appeal_id}/decision")
def decide_appeal(market_id: int, appeal_id: int, payload: AppealDecisionIn,
                  db: Session = Depends(get_db), user: CurrentUser = None,
                  _a: None = Depends(require_market_admin)):
    a = db.get(ScoreAppeal, appeal_id)
    if a is None or a.market_id != market_id:
        raise NotFound("اعتراض یافت نشد")
    row = reputation_service.decide_appeal(db, user, a, decision=payload.decision,
                                           note=payload.note,
                                           exclude_event_ids=payload.exclude_event_ids)
    db.commit()
    return {"id": row.id, "status": row.status}


@router.get("/markets/{market_id}/admin/reputation/events")
def list_events(market_id: int, user_id: int | None = None, dimension: str | None = None,
                db: Session = Depends(get_db), user: CurrentUser = None,
                _a: None = Depends(require_market_admin)):
    q = db.query(PerformanceEvent).filter(PerformanceEvent.market_id == market_id)
    if user_id:
        q = q.filter(PerformanceEvent.user_id == user_id)
    if dimension:
        q = q.filter(PerformanceEvent.dimension == dimension)
    rows = q.order_by(PerformanceEvent.id.desc()).limit(300).all()
    return {"items": [{"id": e.id, "user_id": e.user_id, "dimension": e.dimension,
                       "metric_key": e.metric_key,
                       "metric_label": reputation_service.METRIC_LABELS_FA.get(e.metric_key, e.metric_key),
                       "value": e.value, "order_id": e.order_id, "source": e.source,
                       "excluded": e.excluded, "exclusion_reason": e.exclusion_reason,
                       "note": e.note, "occurred_at": iso(e.occurred_at)} for e in rows]}


class ManualEventIn(BaseModel):
    user_id: int
    dimension: str
    metric_key: str
    value: int = Field(ge=0, le=100)
    reason: str = Field(min_length=10)


@router.post("/markets/{market_id}/admin/reputation/manual-events")
def manual_event(market_id: int, payload: ManualEventIn, db: Session = Depends(get_db),
                 user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    """اصلاح دستی امتیاز — فقط با انتصاب مجوز score_adjustment، دلیل مستند و ممیزی کامل."""
    if payload.dimension not in reputation_service.DIMENSIONS:
        raise ValidationError("بُعد نامعتبر است")
    ev = reputation_service.record_admin_event(
        db, market_id, user, user_id=payload.user_id, dimension=payload.dimension,
        metric_key=payload.metric_key, value=payload.value, reason=payload.reason)
    reputation_service.compute_snapshot(db, market_id, payload.user_id, payload.dimension)
    progression_service.notify_progression_snapshot(db, market_id, payload.user_id)
    db.commit()
    return {"id": ev.id, "excluded": ev.excluded}
