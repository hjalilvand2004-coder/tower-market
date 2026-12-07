"""حکمرانی بازار — منشور نسخه‌دار، اظهار تعارض، پیام ساختاریافته، بازخورد امن،
اقدامات انضباطی، محدودیت تعامل، ممیزی مشاهده، دفتر مالی و نشست‌ها."""
from datetime import timedelta

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.serializers import iso
from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member, require_market_admin
from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (
    CaseCategory, FeedbackStatus, LedgerEntry, ModerationAction, ModerationActionType,
    ModerationStatus, Offer, ProductFeedback, RestrictionStatus, RoleAssignment,
    SensitiveAccessLog, SellerOrder, StructuredMessage, User,
)
from app.models.governance import (
    ConflictDeclaration, FundUsageResolution, InteractionRestriction, PolicyVersion,
)
from app.services import audit_service, governance_service

router = APIRouter(tags=["governance"])


def _is_market_role(db: Session, market_id: int, user: User, roles: list[str]) -> bool:
    if user.is_super_admin:
        return True
    return db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id, RoleAssignment.user_id == user.id,
        RoleAssignment.is_active == True,  # noqa: E712
        RoleAssignment.role.in_(roles)).first() is not None


def _require_officer(db: Session, market_id: int, user: User, extra_roles: list[str]) -> None:
    if not _is_market_role(db, market_id, user, ["market_admin", *extra_roles]):
        raise PermissionDenied("دسترسی نیازمند نقش مدیریتی/مقرر است")


def _sub_order_for(db: Session, seller_order_id: int, user: User) -> SellerOrder:
    so = db.get(SellerOrder, seller_order_id)
    if so is None:
        raise NotFound("زیرسفارش یافت نشد")
    from app.models import Order, SellerProfile
    order = db.get(Order, so.order_id)
    sp = db.get(SellerProfile, so.seller_profile_id)
    is_buyer = order is not None and order.buyer_id == user.id
    is_seller = sp is not None and sp.user_id == user.id
    if not (is_buyer or is_seller or user.is_super_admin):
        raise PermissionDenied("این سفارش متعلق به شما نیست")
    return so


# ── منشور رفتار و پذیرش نسخه‌دار (۳.۱) ──

@router.get("/markets/{market_id}/policies")
def list_policies(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    rows = db.query(PolicyVersion).filter(
        PolicyVersion.market_id.in_([market_id, None]),
        PolicyVersion.is_active == True).all()  # noqa: E712
    return {"items": [{"id": p.id, "scope": p.scope, "title": p.title,
                       "version_label": p.version_label, "content": p.content,
                       "effective_from": iso(p.effective_from)} for p in rows]}


@router.get("/markets/{market_id}/policies/status")
def my_policy_status(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    return {"missing": governance_service.ensure_policy_accepted(
        db, market_id, user, ["conduct", "financial", "welfare"])}


class PolicyAcceptIn(BaseModel):
    version_ids: list[int]


@router.post("/markets/{market_id}/policies/accept")
def accept_policies(market_id: int, payload: PolicyAcceptIn, request: Request,
                    db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    n = governance_service.accept_policies(db, market_id, user, payload.version_ids,
                                           ip=request.client.host if request.client else None)
    db.commit()
    return {"accepted": n}


class PolicyVersionIn(BaseModel):
    scope: str = Field(pattern="^(conduct|financial|cancellation|welfare)$")
    title: str
    content: str
    version_label: str = "1.7.0"


@router.post("/markets/{market_id}/admin/policies")
def create_policy_version(market_id: int, payload: PolicyVersionIn,
                          db: Session = Depends(get_db),
                          _admin: None = Depends(require_market_admin)):
    if payload.scope == "welfare":
        pass
    old = governance_service.active_policy(db, market_id, payload.scope)
    if old is not None:
        old.is_active = False
    pv = PolicyVersion(market_id=market_id, scope=payload.scope, title=payload.title,
                       version_label=payload.version_label, content=payload.content,
                       is_active=True)
    db.add(pv)
    db.flush()
    audit_service.log_action(db, action="policy.publish", market_id=market_id,
                             entity_type="policy_version", entity_id=pv.id,
                             after={"scope": payload.scope, "version": payload.version_label})
    db.commit()
    return {"id": pv.id, "scope": pv.scope, "version_label": pv.version_label}


# ── اظهار تعارض منافع (۴.۳) ──

class ConflictDeclIn(BaseModel):
    scope: str = Field(pattern="^(supplier|case|user|offer)$")
    target_ref: str | None = None
    note: str | None = None


@router.post("/markets/{market_id}/conflict-declarations")
def declare_conflict(market_id: int, payload: ConflictDeclIn, db: Session = Depends(get_db),
                     user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    from app.services.dispute_case_service import declare_conflict
    row = declare_conflict(db, market_id, user, scope=payload.scope,
                           target_ref=payload.target_ref, note=payload.note)
    db.commit()
    return {"id": row.id, "scope": row.scope, "target_ref": row.target_ref}


@router.get("/markets/{market_id}/admin/conflict-declarations")
def list_conflicts(market_id: int, db: Session = Depends(get_db),
                   user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    rows = db.query(ConflictDeclaration).filter(
        ConflictDeclaration.market_id == market_id).order_by(ConflictDeclaration.id.desc()).all()
    return {"items": [{"id": r.id, "declarant_id": r.declarant_id, "scope": r.scope,
                       "target_ref": r.target_ref, "note": r.note, "created_at": iso(r.created_at)}
                      for r in rows]}


# ── پیام ساختاریافته (۳.۲) ──

class StructuredMessageIn(BaseModel):
    template: str
    body: str | None = None


@router.post("/me/seller-orders/{seller_order_id}/not-received")
def report_not_received(seller_order_id: int, payload: dict, db: Session = Depends(get_db),
                        user: CurrentUser = None):
    """گزارش «تحویل ثبت شده ولی کالا دریافت نشده» — ثبت تحویل، حق اعتراض را از بین نمی‌برد."""
    from app.models import DeliveryDiscrepancy, Order
    so = _sub_order_for(db, seller_order_id, user)
    order = db.get(Order, so.order_id)
    if order.buyer_id != user.id:
        raise PermissionDenied("فقط خریدار امکان گزارش عدم دریافت دارد")
    desc = DeliveryDiscrepancy(
        market_id=so.market_id, seller_order_id=so.id, reported_by_id=user.id,
        kind="not_received", description=(payload.get("description") or "").strip() or None)
    db.add(desc)
    db.flush()
    audit_service.log_action(db, action="delivery.not_received_report", market_id=so.market_id,
                             actor=user, entity_type="delivery_discrepancy", entity_id=desc.id)
    db.commit()
    return {"id": desc.id, "status": desc.status,
            "note": "بررسی توسط رسیدگی‌کنندهٔ اختلاف انجام می‌شود؛ کد تحویل فقط اثبات یک اقدام است."}


@router.get("/me/seller-orders/{seller_order_id}/messages")
def list_structured_messages(seller_order_id: int, db: Session = Depends(get_db),
                             user: CurrentUser = None):
    _sub_order_for(db, seller_order_id, user)
    rows = db.query(StructuredMessage).filter(
        StructuredMessage.seller_order_id == seller_order_id).order_by(StructuredMessage.id).all()
    labels = governance_service.MESSAGE_LABELS_FA
    return {"items": [{"id": m.id, "sender_side": m.sender_side, "template": m.template,
                       "label": labels.get(m.template, m.template), "body": m.body,
                       "reported": m.reported, "created_at": iso(m.created_at)} for m in rows]}


@router.post("/me/seller-orders/{seller_order_id}/messages")
def send_structured_message(seller_order_id: int, payload: StructuredMessageIn,
                            db: Session = Depends(get_db), user: CurrentUser = None):
    so = _sub_order_for(db, seller_order_id, user)
    from app.models import SellerProfile, Order
    sp = db.get(SellerProfile, so.seller_profile_id)
    order = db.get(Order, so.order_id)
    if order.buyer_id == user.id:
        side, counterpart = "buyer", sp.user_id
    else:
        side, counterpart = "seller", order.buyer_id
    msg = governance_service.send_structured_message(
        db, so.market_id, so.id, user, side, payload.template, payload.body, counterpart)
    db.commit()
    return {"id": msg.id, "template": msg.template, "created_at": iso(msg.created_at)}


# ── بازخورد امن و ساختاریافته (۳.۴) ──

class FeedbackIn(BaseModel):
    match: int = Field(ge=1, le=5)
    packaging: int = Field(ge=1, le=5)
    timeliness: int = Field(ge=1, le=5)
    completeness: int = Field(ge=1, le=5)
    responsiveness: int = Field(ge=1, le=5)
    note: str | None = None


@router.post("/me/seller-orders/{seller_order_id}/feedback")
def create_feedback(seller_order_id: int, payload: FeedbackIn, db: Session = Depends(get_db),
                    user: CurrentUser = None):
    so = _sub_order_for(db, seller_order_id, user)
    from app.models import Order, OrderItem, SellerOrderStatus
    order = db.get(Order, so.order_id)
    if so.status != SellerOrderStatus.delivered:
        raise Conflict("بازخورد فقط پس از تحویل واقعی ثبت می‌شود")
    item = db.query(OrderItem).filter(OrderItem.seller_order_id == so.id).first()
    fb = governance_service.create_feedback(
        db, so.market_id, order_id=order.id, seller_order_id=so.id,
        offer_id=item.offer_id if item is not None else 0,
        product_id=item.product_id if item is not None else 0,
        buyer=user, scores=payload.model_dump(exclude={"note"}), note=payload.note)
    db.commit()
    return {"id": fb.id, "alias_label": fb.alias_label}


@router.get("/offers/{offer_id}/feedbacks")
def offer_feedbacks(offer_id: int, db: Session = Depends(get_db)):
    """نمای عمومی بازخوردها — فقط نام مستعار؛ هویت واقعی در سامانهٔ رسیدگی جدا است."""
    rows = db.query(ProductFeedback).filter(
        ProductFeedback.offer_id == offer_id,
        ProductFeedback.status == FeedbackStatus.published).order_by(ProductFeedback.id.desc()).all()
    items = [{"id": f.id, "alias_label": f.alias_label, "match": f.score_match,
              "packaging": f.score_packaging, "timeliness": f.score_timeliness,
              "completeness": f.score_completeness, "responsiveness": f.score_responsiveness,
              "note": f.note, "seller_reply": f.seller_reply, "created_at": iso(f.created_at)}
             for f in rows]
    avg = round(sum((f["match"] + f["packaging"] + f["timeliness"] + f["completeness"]
                     + f["responsiveness"]) / 5 for f in items) / len(items), 1) if items else None
    # امتیاز تجمیعی با تعداد بسیار کم، با احتیاط نمایش داده می‌شود
    caution = len(items) < 3
    return {"items": items, "avg": avg, "small_sample_caution": caution,
            "privacy_note": "امتیازها ساختاریافته‌اند و نام خریدار منتشر نمی‌شود؛ "
                            "در جامعهٔ کوچک برج، ناشناسی کامل تضمین نمی‌شود."}


class FeedbackReplyIn(BaseModel):
    body: str = Field(max_length=500)


@router.post("/me/feedbacks/{feedback_id}/reply")
def reply_feedback(feedback_id: int, payload: FeedbackReplyIn, db: Session = Depends(get_db),
                   user: CurrentUser = None):
    fb = db.get(ProductFeedback, feedback_id)
    if fb is None:
        raise NotFound("بازخورد یافت نشد")
    from app.models import SellerProfile
    sp = db.query(SellerProfile).filter(SellerProfile.user_id == user.id,
                                        SellerProfile.market_id == fb.market_id).first()
    if sp is None or fb.buyer_id == user.id:
        raise PermissionDenied("فقط فروشندهٔ همان خرید امکان پاسخ دارد")
    if fb.seller_reply:
        raise Conflict("پاسخ قبلاً ثبت شده است")
    fb.seller_reply = payload.body.strip()
    db.commit()
    return {"id": fb.id, "seller_reply": fb.seller_reply}


@router.post("/markets/{market_id}/admin/feedbacks/{feedback_id}/hide")
def hide_feedback(market_id: int, feedback_id: int, payload: dict,
                  db: Session = Depends(get_db), user: CurrentUser = None,
                  _a: None = Depends(require_market_admin)):
    fb = db.get(ProductFeedback, feedback_id)
    if fb is None or fb.market_id != market_id:
        raise NotFound("بازخورد یافت نشد")
    governance_service.hide_feedback(db, user, fb, payload.get("reason", ""))
    db.commit()
    return {"id": fb.id, "status": fb.status}


# ── اقدامات انضباطی متناسب + محدودیت تعامل (۴.۴ / ۳.۳) ──

class ModerationIn(BaseModel):
    action_type: str
    reason: str
    target_user_id: int | None = None
    target_seller_profile_id: int | None = None
    target_offer_id: int | None = None
    case_id: int | None = None
    hours: int | None = None


@router.get("/markets/{market_id}/admin/moderation-actions")
def list_moderation(market_id: int, db: Session = Depends(get_db),
                    user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    rows = db.query(ModerationAction).filter(
        ModerationAction.market_id == market_id).order_by(ModerationAction.id.desc()).all()
    return {"items": [{"id": a.id, "action_type": a.action_type, "reason": a.reason,
                       "status": a.status, "is_emergency": a.is_emergency,
                       "target_user_id": a.target_user_id,
                       "target_seller_profile_id": a.target_seller_profile_id,
                       "target_offer_id": a.target_offer_id, "expires_at": iso(a.expires_at),
                       "created_at": iso(a.created_at)} for a in rows]}


@router.post("/markets/{market_id}/admin/moderation-actions")
def create_moderation(market_id: int, payload: ModerationIn, db: Session = Depends(get_db),
                      user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    if payload.action_type not in {t.value for t in ModerationActionType}:
        raise ValidationError("نوع اقدام نامعتبر است")
    act = governance_service.apply_moderation(
        db, market_id, user, action_type=payload.action_type, reason=payload.reason,
        target_user_id=payload.target_user_id,
        target_seller_profile_id=payload.target_seller_profile_id,
        target_offer_id=payload.target_offer_id, case_id=payload.case_id,
        hours=payload.hours)
    db.commit()
    return {"id": act.id, "status": act.status, "expires_at": iso(act.expires_at)}


@router.post("/markets/{market_id}/admin/moderation-actions/{action_id}/revoke")
def revoke_moderation(market_id: int, action_id: int, payload: dict,
                      db: Session = Depends(get_db), user: CurrentUser = None,
                      _a: None = Depends(require_market_admin)):
    act = db.get(ModerationAction, action_id)
    if act is None or act.market_id != market_id:
        raise NotFound("اقدام یافت نشد")
    governance_service.revoke_moderation(db, user, act, payload.get("note", ""))
    db.commit()
    return {"id": act.id, "status": act.status}


class RestrictionIn(BaseModel):
    user_a_id: int
    user_b_id: int
    reason: str
    days: int | None = None
    blocks_new_orders: bool = True
    blocks_messages: bool = True
    force_intermediary_delivery: bool = False


@router.post("/markets/{market_id}/admin/interaction-restrictions")
def create_restriction(market_id: int, payload: RestrictionIn, db: Session = Depends(get_db),
                       user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    if payload.user_a_id == payload.user_b_id:
        raise ValidationError("دو طرف باید متفاوت باشند")
    r = InteractionRestriction(
        market_id=market_id, user_a_id=payload.user_a_id, user_b_id=payload.user_b_id,
        reason=payload.reason, blocks_new_orders=payload.blocks_new_orders,
        blocks_messages=payload.blocks_messages,
        force_intermediary_delivery=payload.force_intermediary_delivery,
        until=now_utc() + timedelta(days=payload.days) if payload.days else None,
        created_by_id=user.id)
    db.add(r)
    db.flush()
    # محرمانه: هیچ اعلان عمومی ارسال نمی‌شود
    audit_service.log_action(db, action="restriction.create", market_id=market_id, actor=user,
                             entity_type="interaction_restriction", entity_id=r.id)
    db.commit()
    return {"id": r.id, "status": r.status, "until": iso(r.until)}


@router.get("/markets/{market_id}/admin/interaction-restrictions")
def list_restrictions(market_id: int, db: Session = Depends(get_db),
                      user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    rows = db.query(InteractionRestriction).filter(
        InteractionRestriction.market_id == market_id).order_by(InteractionRestriction.id.desc()).all()
    return {"items": [{"id": r.id, "user_a_id": r.user_a_id, "user_b_id": r.user_b_id,
                       "reason": r.reason, "status": r.status, "until": iso(r.until),
                       "force_intermediary_delivery": r.force_intermediary_delivery}
                      for r in rows]}


@router.post("/markets/{market_id}/admin/interaction-restrictions/{rid}/revoke")
def revoke_restriction(market_id: int, rid: int, payload: dict, db: Session = Depends(get_db),
                       user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    r = db.get(InteractionRestriction, rid)
    if r is None or r.market_id != market_id:
        raise NotFound("محدودیت یافت نشد")
    r.status = RestrictionStatus.revoked
    r.reviewed_note = payload.get("note", "")
    db.commit()
    return {"id": r.id, "status": r.status}


# ── ممیزی مشاهدهٔ اطلاعات حساس (۸/۹) ──

@router.get("/markets/{market_id}/admin/sensitive-access-logs")
def sensitive_access_logs(market_id: int, db: Session = Depends(get_db),
                          user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    _require_officer(db, market_id, user, ["auditor"])
    rows = db.query(SensitiveAccessLog).filter(
        SensitiveAccessLog.market_id == market_id).order_by(SensitiveAccessLog.id.desc()).limit(200).all()
    return {"items": [{"id": r.id, "viewer_id": r.viewer_id, "viewer_role": r.viewer_role,
                       "entity_type": r.entity_type, "entity_id": r.entity_id,
                       "reason": r.reason, "created_at": iso(r.created_at)} for r in rows]}


# ── دفتر مالی جدا و گزارش ماهانه (۷) ──

@router.get("/markets/{market_id}/admin/ledger")
def view_ledger(market_id: int, reason: str, db: Session = Depends(get_db),
                user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    _require_officer(db, market_id, user, ["finance_officer"])
    governance_service.log_sensitive_access(db, user, market_id, "ledger", None, reason=reason)
    rows = db.query(LedgerEntry).filter(
        LedgerEntry.market_id == market_id).order_by(LedgerEntry.id.desc()).limit(300).all()
    db.commit()
    return {"items": [{"id": e.id, "entry_group": e.entry_group, "from": e.from_account,
                       "to": e.to_account, "amount_rials": e.amount_rials, "note": e.note,
                       "entity_type": e.entity_type, "entity_id": e.entity_id,
                       "reversal_of": e.reversal_of, "created_at": iso(e.created_at)}
                      for e in rows]}


@router.get("/markets/{market_id}/admin/financial-report")
def financial_report(market_id: int, period: str | None = None, reason: str = "گزارش ماهانهٔ مالی",
                     db: Session = Depends(get_db), user: CurrentUser = None,
                     _a: None = Depends(require_market_admin)):
    _require_officer(db, market_id, user, ["finance_officer"])
    governance_service.log_sensitive_access(db, user, market_id, "ledger", None, reason=reason)
    report = governance_service.monthly_financial_report(db, market_id, period)
    db.commit()
    return report


class FundUsageIn(BaseModel):
    title: str
    amount_rials: int
    usage_note: str | None = None
    period_label: str | None = None


@router.post("/markets/{market_id}/admin/fund-usages")
def create_fund_usage(market_id: int, payload: FundUsageIn, db: Session = Depends(get_db),
                      user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    _require_officer(db, market_id, user, ["finance_officer"])
    if payload.amount_rials <= 0:
        raise ValidationError("مبلغ باید مثبت باشد")
    row = FundUsageResolution(market_id=market_id, title=payload.title,
                              amount_rials=payload.amount_rials,
                              usage_note=payload.usage_note, period_label=payload.period_label,
                              approver_ids={"created_by": user.id}, created_by_id=user.id)
    db.add(row)
    db.commit()
    return {"id": row.id}


# ── نشست‌ها (۸) ──

@router.get("/me/sessions")
def my_sessions(db: Session = Depends(get_db), user: CurrentUser = None):
    return {"items": governance_service.list_sessions(db, user)}


@router.post("/me/sessions/revoke-all")
def revoke_my_sessions(db: Session = Depends(get_db), user: CurrentUser = None):
    governance_service.revoke_all_sessions(db, user)
    db.commit()
    return {"ok": True}
