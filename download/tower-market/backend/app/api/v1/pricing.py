"""شاهد قیمت بیرونی — ثبت لینک، بررسی انسانی، واکشی امن و مقایسهٔ قابل‌مقایسه (v1.16).

نسخهٔ اول: ثبت لینک + تأیید انسانی؛ سرور هر URL را خودکار باز نمی‌کند. واکشی فقط برای
دامنه‌های مصوب و در پردازشگر جدا از درخواست خرید انجام می‌شود؛ در پرتیبل با اجرای دستی مدیر.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member, require_market_admin, require_seller
from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (MatchConfidence, Offer, PriceFetchJob, PriceFetchJobStatus, PriceLinkSubmission,
                        PriceObservation, PriceSource, PriceSourceKind, PriceSourceStatus,
                        PriceSubmissionStatus, SellerProfile)
from app.services import audit_service, feature_service, pricing_service

router = APIRouter(tags=["pricing"])


def _assert_pricing_op(db: Session, market_id: int, op_key: str, user) -> None:
    role = feature_service.user_market_role(db, market_id, user)
    feature_service.assert_op_allowed(db, market_id, op_key, role=role)


@router.get("/markets/{market_id}/catalog/offers/{offer_id}/price-comparison")
def price_comparison(market_id: int, offer_id: int, db: Session = Depends(get_db),
                     user: CurrentUser = None):
    """نمایش به خریدار — بازه یا یک نمونه یا پیام «قابل اتکا در دسترس نیست»."""
    require_active_member(market_id=market_id, db=db, user=user)
    offer = db.get(Offer, offer_id)
    if offer is None or offer.market_id != market_id:
        raise NotFound("عرضه یافت نشد")
    try:
        feature_service.assert_op_allowed(db, market_id, "pricing.show_to_buyer", role="buyer")
    except PermissionDenied:
        return {"enabled": False, "status": "hidden",
                "message": "نمایش قیمت بیرونی برای این برج فعال نیست"}
    return pricing_service.price_comparison(db, offer)


class LinkIn(BaseModel):
    url: str
    offer_id: int | None = None
    note: str | None = None


@router.post("/markets/{market_id}/pricing/link-submissions")
def submit_link(market_id: int, payload: LinkIn, db: Session = Depends(get_db),
                user: CurrentUser = None):
    """معرفی شاهد توسط فروشنده/ساکن — قیمت ادعایی تا بررسی «تأییدنشده» است."""
    require_active_member(market_id=market_id, db=db, user=user)
    _assert_pricing_op(db, market_id, "pricing.submit_link", user)
    if payload.offer_id is not None:
        offer = db.get(Offer, payload.offer_id)
        if offer is None or offer.market_id != market_id:
            raise NotFound("عرضه یافت نشد")
    sub = pricing_service.submit_link(db, market_id, payload.url, user.id,
                                      offer_id=payload.offer_id, note=payload.note)
    db.commit()
    return {"id": sub.id, "status": sub.status,
            "message": "لینک در صف بررسی قرار گرفت؛ تا تأیید انسانی واکشی نمی‌شود"}


@router.get("/markets/{market_id}/admin/pricing/submissions")
def list_submissions(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                     _ra=Depends(require_market_admin), status: str | None = None):
    """صف بررسی — هویت ثبت‌کننده برای داور/مدیر قابل مشاهده است."""
    q = db.query(PriceLinkSubmission).filter(PriceLinkSubmission.market_id == market_id)
    if status:
        q = q.filter(PriceLinkSubmission.status == status)
    from app.api.v1.serializers import iso
    rows = q.order_by(PriceLinkSubmission.id.desc()).limit(100).all()
    return {"items": [{"id": s.id, "url": s.url, "offer_id": s.offer_id, "note": s.note,
                       "submitted_by_id": s.submitted_by_id, "status": s.status,
                       "source_id": s.source_id, "verify_note": s.verify_note,
                       "decided_at": iso(s.decided_at)} for s in rows]}


class VerifyIn(BaseModel):
    source_name: str
    kind: str = PriceSourceKind.manual_link
    base_domain: str | None = None
    robots_note: str | None = None


@router.post("/markets/{market_id}/admin/pricing/submissions/{submission_id}/verify")
def verify_submission(market_id: int, submission_id: int, payload: VerifyIn,
                      db: Session = Depends(get_db), user: CurrentUser = None,
                      _ra=Depends(require_market_admin)):
    if payload.kind not in (PriceSourceKind.manual_link, PriceSourceKind.official_api,
                            PriceSourceKind.allowed_crawl):
        raise ValidationError("نوع منبع نامعتبر است")
    sub = db.get(PriceLinkSubmission, submission_id)
    if sub is None or sub.market_id != market_id:
        raise NotFound("پیشنهاد لینک یافت نشد")
    src = pricing_service.verify_submission(db, sub, user, payload.source_name, payload.kind,
                                            payload.base_domain or "", payload.robots_note)
    audit_service.log_action(db, action="pricing.source.verify", market_id=market_id, actor=user,
                             entity_type="price_source", entity_id=src.id,
                             after={"name": src.name, "kind": src.kind, "domain": src.base_domain})
    db.commit()
    return {"source_id": src.id, "submission_status": sub.status}


class RejectIn(BaseModel):
    note: str | None = None


@router.post("/markets/{market_id}/admin/pricing/submissions/{submission_id}/reject")
def reject_submission(market_id: int, submission_id: int, payload: RejectIn,
                      db: Session = Depends(get_db), user: CurrentUser = None,
                      _ra=Depends(require_market_admin)):
    sub = db.get(PriceLinkSubmission, submission_id)
    if sub is None or sub.market_id != market_id:
        raise NotFound("پیشنهاد لینک یافت نشد")
    pricing_service.reject_submission(db, sub, user, payload.note)
    audit_service.log_action(db, action="pricing.submission.reject", market_id=market_id,
                             actor=user, entity_type="price_link_submission", entity_id=sub.id)
    db.commit()
    return {"ok": True, "status": sub.status}


class SourceIn(BaseModel):
    name: str
    kind: str = PriceSourceKind.manual_link
    base_domain: str
    robots_note: str | None = None
    min_interval_seconds: int = Field(default=3600, ge=60)


@router.post("/markets/{market_id}/admin/pricing/sources")
def create_source(market_id: int, payload: SourceIn, db: Session = Depends(get_db),
                  user: CurrentUser = None, _ra=Depends(require_market_admin)):
    """اتصال به یک منبع رسمی/مصوب — واکشی خودکار فقط با دامنهٔ مصوب."""
    if payload.kind not in (PriceSourceKind.manual_link, PriceSourceKind.official_api,
                            PriceSourceKind.allowed_crawl):
        raise ValidationError("نوع منبع نامعتبر است")
    domain = payload.base_domain.lower().strip().lstrip(".")
    if "/" in domain or "@" in domain:
        raise ValidationError("دامنه نامعتبر است")
    src = PriceSource(market_id=market_id, name=payload.name, kind=payload.kind,
                      base_domain=domain, min_interval_seconds=payload.min_interval_seconds,
                      robots_note=payload.robots_note, verified_by_id=user.id)
    db.add(src)
    db.flush()
    audit_service.log_action(db, action="pricing.source.create", market_id=market_id, actor=user,
                             entity_type="price_source", entity_id=src.id,
                             after={"kind": src.kind, "domain": src.base_domain})
    db.commit()
    return {"id": src.id, "status": src.status}


@router.get("/markets/{market_id}/admin/pricing/sources")
def list_sources(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                 _ra=Depends(require_market_admin)):
    rows = db.query(PriceSource).filter(PriceSource.market_id == market_id).order_by(
        PriceSource.id.desc()).all()
    from app.api.v1.serializers import iso
    return {"items": [{"id": s.id, "name": s.name, "kind": s.kind, "base_domain": s.base_domain,
                       "status": s.status, "consecutive_failures": s.consecutive_failures,
                       "last_error": s.last_error, "robots_note": s.robots_note} for s in rows]}


class FetchRunIn(BaseModel):
    source_id: int
    url: str | None = None


@router.post("/markets/{market_id}/admin/pricing/fetch/run")
def fetch_run(market_id: int, payload: FetchRunIn, db: Session = Depends(get_db),
              user: CurrentUser = None, _ra=Depends(require_market_admin)):
    """صف و اجرای پردازشگر قیمت — جدا از درخواست خرید؛ توقف/خرابی آن خرید را مختل نمی‌کند."""
    _assert_pricing_op(db, market_id, "pricing.auto_fetch", user)
    src = db.get(PriceSource, payload.source_id)
    if src is None or src.market_id != market_id:
        raise NotFound("منبع یافت نشد")
    if src.status != PriceSourceStatus.active:
        raise Conflict("منبع متوقف یا خراب است؛ پس از بازبینی فعال کنید")
    url = payload.url
    if not url:
        sub = db.query(PriceLinkSubmission).filter(
            PriceLinkSubmission.source_id == src.id,
            PriceLinkSubmission.status == PriceSubmissionStatus.verified,
        ).order_by(PriceLinkSubmission.id.desc()).first()
        if sub is None:
            raise ValidationError("برای این منبع لینک تأییدشده‌ای ثبت نشده است")
        url = sub.url
    job = pricing_service.queue_fetch_job(db, src, url, requested_by_id=user.id)
    result = pricing_service.run_pending_jobs(db, max_jobs=5)
    audit_service.log_action(db, action="pricing.fetch.run", market_id=market_id, actor=user,
                             entity_type="price_fetch_job", entity_id=job.id, after=result)
    db.commit()
    j = db.get(PriceFetchJob, job.id)
    return {"job_id": job.id, "job_status": j.status, "observation_id": j.observation_id,
            "error": j.error, "summary": result}


class ObservationIn(BaseModel):
    url: str
    product_title: str
    brand_model: str | None = None
    external_id: str | None = None
    size_text: str | None = None
    condition: str = "new"
    in_stock: bool = True
    amount: int = Field(gt=0)
    currency_text: str
    discount_note: str | None = None
    shipping_known: bool = False
    source_id: int | None = None
    offer_id: int | None = None


@router.post("/markets/{market_id}/admin/pricing/observations")
def create_observation(market_id: int, payload: ObservationIn, db: Session = Depends(get_db),
                       user: CurrentUser = None, _ra=Depends(require_market_admin)):
    """ثبت دستی شاهد (بررسی انسانی) — ریال/تومان حدس زده نمی‌شود؛ واحد مبهم = نامطمئن."""
    amount = pricing_service.parse_amount(str(payload.amount))
    if amount is None:
        raise ValidationError("مبلغ نامعتبر است")
    currency = pricing_service.detect_currency(payload.currency_text or "")
    size_value, size_unit = (None, None)
    if payload.size_text:
        size_value, size_unit = pricing_service.parse_size(payload.size_text)
    if payload.condition not in ("new", "used"):
        raise ValidationError("وضعیت کالا باید new یا used باشد")
    obs = PriceObservation(
        market_id=market_id, source_id=payload.source_id, url=payload.url[:600],
        product_title=payload.product_title[:200], brand_model=payload.brand_model,
        external_id=payload.external_id, size_value=size_value, size_unit=size_unit,
        condition=payload.condition, in_stock=payload.in_stock, amount=amount,
        currency=currency, amount_toman=pricing_service.to_toman(amount, currency),
        discount_note=payload.discount_note, shipping_known=payload.shipping_known,
        observed_at=now_utc(), confidence=MatchConfidence.uncertain,
        recorded_by_id=user.id)
    db.add(obs)
    db.flush()
    auto = []
    if payload.offer_id is not None:
        offer = db.get(Offer, payload.offer_id)
        if offer is None or offer.market_id != market_id:
            raise NotFound("عرضه یافت نشد")
        conf, basis = pricing_service.match_confidence(db, obs, offer)
        obs.confidence = conf
        obs.match_basis = basis
        if conf != MatchConfidence.uncertain:
            auto = pricing_service.auto_match(db, obs)
    audit_service.log_action(db, action="pricing.observation.create", market_id=market_id,
                             actor=user, entity_type="price_observation", entity_id=obs.id,
                             after={"amount": amount, "currency": currency,
                                    "confidence": obs.confidence})
    db.commit()
    return {"observation_id": obs.id, "confidence": obs.confidence, "currency": currency,
            "amount_toman": obs.amount_toman, "matches_created": len(auto)}


class MatchIn(BaseModel):
    observation_id: int
    offer_id: int
    confidence: str
    basis: str | None = None


@router.post("/markets/{market_id}/admin/pricing/matches/verify")
def verify_match(market_id: int, payload: MatchIn, db: Session = Depends(get_db),
                 user: CurrentUser = None, _ra=Depends(require_market_admin)):
    """تأیید انسانی تطبیق — رد تطبیق قبلی، شاهد تاریخیِ پروندهٔ قبلی را پاک نمی‌کند."""
    obs = db.get(PriceObservation, payload.observation_id)
    if obs is None or obs.market_id != market_id:
        raise NotFound("مشاهده یافت نشد")
    offer = db.get(Offer, payload.offer_id)
    if offer is None or offer.market_id != market_id:
        raise NotFound("عرضه یافت نشد")
    m = pricing_service.verify_match(db, obs, offer, payload.confidence, payload.basis, user.id)
    audit_service.log_action(db, action="pricing.match.verify", market_id=market_id, actor=user,
                             entity_type="product_price_match", entity_id=m.id,
                             after={"confidence": m.confidence, "basis": m.basis})
    db.commit()
    return {"match_id": m.id, "confidence": m.confidence}


@router.get("/markets/{market_id}/admin/pricing/matches")
def list_matches(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                 _ra=Depends(require_market_admin), offer_id: int | None = None):
    """صف بررسی تطبیق — شواهد نامطمئن فقط برای بررسی داخلی نمایش داده می‌شوند."""
    from app.models import ProductPriceMatch
    q = db.query(ProductPriceMatch).filter(ProductPriceMatch.market_id == market_id)
    if offer_id:
        q = q.filter(ProductPriceMatch.offer_id == offer_id)
    from app.api.v1.serializers import iso
    rows = q.order_by(ProductPriceMatch.id.desc()).limit(100).all()
    out = []
    for m in rows:
        obs = db.get(PriceObservation, m.observation_id)
        out.append({"id": m.id, "offer_id": m.offer_id, "observation_id": m.observation_id,
                    "confidence": m.confidence, "basis": m.basis, "is_active": m.is_active,
                    "amount_toman": obs.amount_toman if obs else None,
                    "currency": obs.currency if obs else None,
                    "product_title": obs.product_title if obs else None,
                    "size": f"{obs.size_value} {obs.size_unit}" if obs and obs.size_value else None,
                    "observed_at": iso(obs.observed_at) if obs else None})
    return {"items": out}
