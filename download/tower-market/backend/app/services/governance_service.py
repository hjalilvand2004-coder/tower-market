"""سرویس حکمرانی — منشور نسخه‌دار، محدودیت تعامل، اقدامات انضباطی متناسب،
ممیزی مشاهدهٔ اطلاعات حساس، پیام ساختاریافته، بازخورد امن و دفتر مالی جدا.

اصول کلیدی:
- تغییر نسخهٔ مقررات خودکار روی پذیرش‌ها/سفارش‌های قبلی اعمال نمی‌شود.
- مشاهدهٔ اطلاعات حساس بدون دلیل عملیاتی ممکن نیست و ثبت می‌شود.
- اصلاح مالی فقط با سند معکوس انجام می‌شود؛ سابقهٔ دفتر حذف نمی‌شود.
"""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (
    CaseCategory, FeedbackStatus, InteractionRestriction, LedgerAccount, LedgerEntry,
    MessageTemplate, ModerationAction, ModerationActionType, ModerationStatus,
    Offer, OfferStatus, PolicyAcceptance, PolicyVersion, ProductFeedback,
    RestrictionStatus, SellerProfile, SellerProfileStatus, StructuredMessage, User,
)
from app.services import audit_service, notification_service

# مهلت پاسخ‌گویی هدف بر اساس دستهٔ پرونده (ساعت) — با ظرفیت واقعی تیم قابل تنظیم است
CASE_SLA_HOURS = {
    CaseCategory.behavioral: 12, CaseCategory.financial: 24, CaseCategory.fulfillment: 24,
    CaseCategory.privacy: 24, CaseCategory.quality_safety: 48,
    CaseCategory.management: 72, CaseCategory.abuse: 72,
}

MESSAGING_DAILY_LIMIT = 10  # حداکثر پیام ساختاریافته در روز به‌ازای هر زیرسفارش و هر طرف


# ── منشور و پذیرش نسخه‌دار ──

def active_policy(db: Session, market_id: int | None, scope: str) -> PolicyVersion | None:
    return db.query(PolicyVersion).filter(
        PolicyVersion.market_id.in_([market_id, None]) if market_id else PolicyVersion.market_id.is_(None),
        PolicyVersion.scope == scope,
        PolicyVersion.is_active == True,  # noqa: E712
    ).order_by(PolicyVersion.market_id.desc().nullslast(), PolicyVersion.effective_from.desc()).first()


def ensure_policy_accepted(db: Session, market_id: int, user: User, scopes: list[str]) -> list[dict]:
    """گِیت پذیرش منشور — فهرست مقرراتِ پذیرفته‌نشدهٔ فعال را برمی‌گرداند."""
    missing = []
    for scope in scopes:
        pv = active_policy(db, market_id, scope)
        if pv is None:
            continue
        accepted = db.query(PolicyAcceptance).filter(
            PolicyAcceptance.user_id == user.id,
            PolicyAcceptance.policy_version_id == pv.id,
        ).first()
        if accepted is None:
            missing.append({"scope": scope, "policy_version_id": pv.id,
                            "title": pv.title, "version_label": pv.version_label})
    return missing


def accept_policies(db: Session, market_id: int | None, user: User, version_ids: list[int],
                    ip: str | None = None) -> int:
    n = 0
    for vid in version_ids:
        pv = db.get(PolicyVersion, vid)
        if pv is None or (pv.market_id not in (None, market_id)):
            raise NotFound("نسخهٔ مقررات یافت نشد")
        if not pv.is_active:
            raise Conflict("این نسخهٔ مقررات فعال نیست")
        exists = db.query(PolicyAcceptance).filter(
            PolicyAcceptance.user_id == user.id, PolicyAcceptance.policy_version_id == vid).first()
        if exists is None:
            db.add(PolicyAcceptance(user_id=user.id, market_id=market_id, policy_version_id=vid,
                                    scope=pv.scope, ip=ip))
            n += 1
    db.flush()
    return n


# ── محدودیت تعامل دوطرفه (کم‌تنش، محرمانه، قابل بازبینی) ──

def find_restriction(db: Session, market_id: int, user_a: int, user_b: int,
                     *, blocks: str) -> InteractionRestriction | None:
    r = db.query(InteractionRestriction).filter(
        InteractionRestriction.market_id == market_id,
        InteractionRestriction.user_a_id.in_([user_a, user_b]),
        InteractionRestriction.user_b_id.in_([user_a, user_b]),
        InteractionRestriction.user_a_id != InteractionRestriction.user_b_id,
        InteractionRestriction.status == RestrictionStatus.active,
    ).first()
    if r is None:
        return None
    if r.until and r.until < now_utc():
        r.status = RestrictionStatus.revoked
        db.flush()
        return None
    if blocks == "orders" and not r.blocks_new_orders:
        return None
    if blocks == "messages" and not r.blocks_messages:
        return None
    return r


def guard_new_order(db: Session, market_id: int, buyer_id: int, seller_user_ids: list[int]) -> None:
    """قبل از تبدیل سبد به سفارش: محدودیت تعامل خریدار با هر فروشندهٔ سبد را کنترل می‌کند."""
    for sid in set(seller_user_ids):
        r = find_restriction(db, market_id, buyer_id, sid, blocks="orders")
        if r is not None:
            raise Conflict(
                "به دلیل یک بررسی محرمانه، ثبت سفارش جدید میان شما و این فروشنده فعلاً امکان‌پذیر نیست؛ "
                "سفارش‌های جاری از مسیر واسط پشتیبانی ادامه می‌یابد.")


# ── ممیزی مشاهدهٔ اطلاعات حساس ──

def log_sensitive_access(db: Session, viewer: User, market_id: int | None, entity_type: str,
                         entity_id: int | None, reason: str) -> None:
    """مشاهدهٔ اطلاعات حساس (سفارش ساکنان، تماس تحویل، دفتر مالی، پرونده) — دلیل اجباری است."""
    from app.models import SensitiveAccessLog
    if not reason or len(reason.strip()) < 5:
        raise ValidationError("ثبت دلیل عملیاتی مشاهده الزامی است")
    db.add(SensitiveAccessLog(market_id=market_id, viewer_id=viewer.id,
                              viewer_role="market_admin" if _is_market_admin(db, market_id, viewer) else None,
                              entity_type=entity_type, entity_id=entity_id, reason=reason.strip()))
    db.flush()


def _is_market_admin(db: Session, market_id: int | None, user: User) -> bool:
    if user.is_super_admin:
        return True
    from app.models import MarketRole, RoleAssignment
    q = db.query(RoleAssignment).filter(RoleAssignment.user_id == user.id,
                                        RoleAssignment.role == MarketRole.market_admin,
                                        RoleAssignment.is_active == True)  # noqa: E712
    q = q.filter(RoleAssignment.market_id == market_id) if market_id else q
    return q.first() is not None


# ── اقدامات انضباطی متناسب ──

def apply_moderation(db: Session, market_id: int, actor: User, *, action_type: str,
                     reason: str, target_user_id: int | None = None,
                     target_seller_profile_id: int | None = None,
                     target_offer_id: int | None = None, case_id: int | None = None,
                     hours: int | None = None, is_emergency: bool = False) -> ModerationAction:
    if not reason or len(reason.strip()) < 5:
        raise ValidationError("ثبت دلیل اقدام انضباطی الزامی است")
    expires = now_utc() + timedelta(hours=hours) if hours else None
    act = ModerationAction(market_id=market_id, action_type=action_type, reason=reason.strip(),
                           target_user_id=target_user_id, target_seller_profile_id=target_seller_profile_id,
                           target_offer_id=target_offer_id, case_id=case_id,
                           is_emergency=is_emergency or action_type == ModerationActionType.emergency_suspension,
                           expires_at=expires, created_by_id=actor.id)
    # اثر عملی متناسب با نوع اقدام
    if action_type == ModerationActionType.pause_offer and target_offer_id:
        offer = db.get(Offer, target_offer_id)
        if offer is None:
            raise NotFound("عرضه یافت نشد")
        offer.status = OfferStatus.paused
    if action_type in (ModerationActionType.suspend_selling, ModerationActionType.revoke_seller,
                       ModerationActionType.emergency_suspension):
        sp = db.get(SellerProfile, target_seller_profile_id) if target_seller_profile_id else None
        if sp is None and target_user_id:
            sp = db.query(SellerProfile).filter(SellerProfile.market_id == market_id,
                                                SellerProfile.user_id == target_user_id).first()
        if sp is not None:
            sp.status = SellerProfileStatus.suspended
            _revoke_sessions(db, sp.user_id)  # خروج اجباری پس از لغو نقش/تعلیق
    if action_type == ModerationActionType.suspend_market:
        from app.models import Market
        market = db.get(Market, market_id)
        if market is not None:
            market.is_active = False
    db.add(act)
    db.flush()
    audit_service.log_action(db, action=f"moderation.{action_type}", market_id=market_id, actor=actor,
                             entity_type="moderation", entity_id=act.id, after={"reason": act.reason})
    return act


def revoke_moderation(db: Session, actor: User, act: ModerationAction, note: str) -> ModerationAction:
    act.status = ModerationStatus.revoked
    act.revoked_at = now_utc()
    act.revoked_by_id = actor.id
    act.review_note = note
    # بازگرداندن اثر (فقط موارد قابل بازگشت؛ لغو مجوز فروش با بازبینی ادمین برمی‌گردد)
    if act.action_type == ModerationActionType.pause_offer and act.target_offer_id:
        offer = db.get(Offer, act.target_offer_id)
        if offer is not None and offer.status == OfferStatus.paused:
            offer.status = OfferStatus.approved
    db.flush()
    audit_service.log_action(db, action="moderation.revoke", market_id=act.market_id, actor=actor,
                             entity_type="moderation", entity_id=act.id, after={"note": note})
    return act


def _revoke_sessions(db: Session, user_id: int) -> None:
    from app.models import RefreshTokenRecord
    db.query(RefreshTokenRecord).filter(RefreshTokenRecord.user_id == user_id,
                                        RefreshTokenRecord.revoked_at.is_(None)).update(
        {"revoked_at": now_utc()}, synchronize_session=False)
    db.flush()


def list_sessions(db: Session, user: User) -> list[dict]:
    from app.models import RefreshTokenRecord
    rows = db.query(RefreshTokenRecord).filter(
        RefreshTokenRecord.user_id == user.id,
        RefreshTokenRecord.revoked_at.is_(None),
        RefreshTokenRecord.expires_at > now_utc(),
    ).order_by(RefreshTokenRecord.created_at.desc()).all()
    return [{"id": r.id, "created_at": r.created_at, "expires_at": r.expires_at} for r in rows]


def revoke_all_sessions(db: Session, user: User) -> int:
    _revoke_sessions(db, user.id)
    return 1


# ── پیام ساختاریافته (۳.۲) ──

def send_structured_message(db: Session, market_id: int, seller_order_id: int, sender: User,
                            sender_side: str, template: str, body: str | None,
                            counterpart_user_id: int) -> StructuredMessage:
    if template not in {t.value for t in MessageTemplate}:
        raise ValidationError("قالب پیام نامعتبر است — فقط پیام‌های ساختاریافته مجاز است")
    if find_restriction(db, market_id, sender.id, counterpart_user_id, blocks="messages") is not None:
        raise Conflict("ارتباط مستقیم میان شما و این کاربر محرمانه محدود شده است؛ از پشتیبانی استفاده کنید")
    # محدودیت نرخ
    day_ago = now_utc() - timedelta(days=1)
    n = db.query(StructuredMessage).filter(
        StructuredMessage.seller_order_id == seller_order_id,
        StructuredMessage.sender_id == sender.id,
        StructuredMessage.created_at > day_ago).count()
    if n >= MESSAGING_DAILY_LIMIT:
        raise Conflict("سقف پیام روزانهٔ این سفارش پر شده است؛ برای موارد بیشتری از مسیر رسیدگی استفاده کنید")
    # محدودیت پیام‌رسانی انضباطی
    if db.query(ModerationAction).filter(
            ModerationAction.target_user_id == sender.id,
            ModerationAction.action_type == ModerationActionType.restrict_messaging,
            ModerationStatus.active == ModerationStatus.active).first() is not None:
        raise Conflict("پیام‌رسانی حساب شما موقتاً محدود شده است")
    msg = StructuredMessage(seller_order_id=seller_order_id, market_id=market_id,
                            sender_id=sender.id, sender_side=sender_side,
                            template=template, body=(body or "")[:500] or None)
    db.add(msg)
    db.flush()
    notification_service.notify(
        db, counterpart_user_id, type="structured_message", market_id=market_id,
        title="پیام ساختاریافتهٔ جدید دربارهٔ سفارش",
        body=MESSAGE_LABELS_FA.get(template, template))
    return msg


MESSAGE_LABELS_FA = {
    MessageTemplate.when_delivery.value: "سفارش را چه زمانی تحویل می‌دهید؟",
    MessageTemplate.damaged.value: "کالا ناقص است.",
    MessageTemplate.mismatch.value: "کالا با مشخصات سفارش مطابقت ندارد.",
    MessageTemplate.change_delivery_time.value: "درخواست تغییر زمان تحویل دارم.",
    MessageTemplate.cancel_request.value: "درخواست لغو دارم.",
    MessageTemplate.escalate_support.value: "برای بررسی موضوع، آن را به پشتیبانی ارجاع می‌دهم.",
}


# ── بازخورد امن و ساختاریافته (۳.۴) ──

def create_feedback(db: Session, market_id: int, *, order_id: int, seller_order_id: int,
                    offer_id: int, product_id: int, buyer: User, scores: dict,
                    note: str | None) -> ProductFeedback:
    req = {"match", "packaging", "timeliness", "completeness", "responsiveness"}
    if set(scores) != req or any(not isinstance(v, int) or v < 1 or v > 5 for v in scores.values()):
        raise ValidationError("هر پنج امتیاز بین ۱ تا ۵ الزامی است")
    # جلوگیری از بازخورد تکراری برای همان زیرسفارش
    if db.query(ProductFeedback).filter(ProductFeedback.seller_order_id == seller_order_id).first():
        raise Conflict("برای این سفارش قبلاً بازخورد ثبت شده است")
    seq = db.query(ProductFeedback).filter(ProductFeedback.market_id == market_id).count() + 1
    fb = ProductFeedback(market_id=market_id, order_id=order_id, seller_order_id=seller_order_id,
                         offer_id=offer_id, product_id=product_id, buyer_id=buyer.id,
                         alias_label=f"همسایهٔ {seq:03d}",
                         score_match=scores["match"], score_packaging=scores["packaging"],
                         score_timeliness=scores["timeliness"], score_completeness=scores["completeness"],
                         score_responsiveness=scores["responsiveness"], note=(note or "")[:500] or None)
    db.add(fb)
    db.flush()
    # ── قلاب اعتبار چندبعدی: بازخورد ساختاریافته → رویداد عملکرد فروشنده (بعد از خرید معتبر) ──
    from app.models import SellerOrder as _SO, SellerProfile as _SP
    from app.services import reputation_service as _rep
    _so = db.get(_SO, seller_order_id)
    if _so is not None:
        _sp = db.get(_SP, _so.seller_profile_id)
        if _sp is not None:
            _policy = _rep.active_policy(db, market_id, "sales_performance")
            _minor = _so.total_rials < _policy.min_order_rials  # اثر خریدهای بسیار کوچک محدود می‌شود
            _avg = round(sum(scores.values()) / len(scores) * 20)
            _rep.record_event(db, market_id, _sp.user_id, "sales_performance", "satisfaction",
                              _avg, order_id=seller_order_id, counterparty_id=buyer.id,
                              excluded=_minor, exclusion_reason="minor_order" if _minor else None,
                              note="بازخورد ساختاریافتهٔ خریدار")
            _rep.record_event(db, market_id, _sp.user_id, "sales_performance", "completeness",
                              scores["completeness"] * 20, order_id=seller_order_id,
                              counterparty_id=buyer.id, excluded=_minor,
                              exclusion_reason="minor_order" if _minor else None)
            _rep.compute_snapshot(db, market_id, _sp.user_id, "sales_performance")
    return fb


def hide_feedback(db: Session, admin: User, fb: ProductFeedback, reason: str) -> ProductFeedback:
    """حذف نظر فقط با دلیل؛ نظر منفی صرفاً به دلیل منفی بودن حذف نمی‌شود (مسیر اعتراض: پروندهٔ abuse)."""
    if not reason or len(reason.strip()) < 5:
        raise ValidationError("ثبت دلیل عدم انتشار الزامی است")
    fb.status = FeedbackStatus.hidden
    fb.hidden_reason = reason.strip()
    fb.hidden_by_id = admin.id
    db.flush()
    audit_service.log_action(db, action="feedback.hide", market_id=fb.market_id, actor=admin,
                             entity_type="product_feedback", entity_id=fb.id,
                             after={"reason": fb.hidden_reason})
    return fb


# ── دفتر مالی جدا و ثبت دوطرفه (۷) ──

def post_entry(db: Session, market_id: int, *, group: str, from_account: str, to_account: str,
               amount: int, note: str | None = None, entity_type: str | None = None,
               entity_id: int | None = None, actor_id: int | None = None) -> LedgerEntry:
    if amount <= 0:
        raise ValidationError("مبلغ دفتر باید مثبت باشد")
    for acc in (from_account, to_account):
        if acc not in {a.value for a in LedgerAccount}:
            raise ValidationError("حساب دفتر نامعتبر است")
    e = LedgerEntry(market_id=market_id, entry_group=group, from_account=from_account,
                    to_account=to_account, amount_rials=amount, note=note,
                    entity_type=entity_type, entity_id=entity_id, created_by_id=actor_id)
    db.add(e)
    db.flush()
    return e


def post_reversal(db: Session, entry: LedgerEntry, actor_id: int | None = None) -> LedgerEntry:
    """سند معکوس — تنها راه اصلاح؛ سابقهٔ اصلی حفظ می‌شود."""
    rev = post_entry(db, entry.market_id, group=entry.entry_group + ":rev",
                     from_account=entry.to_account, to_account=entry.from_account,
                     amount=entry.amount_rials,
                     note=f"سند معکوس ثبت #{entry.id}" + (f": {entry.note}" if entry.note else ""),
                     entity_type=entry.entity_type, entity_id=entry.entity_id, actor_id=actor_id)
    rev.reversal_of = entry.id
    db.flush()
    return rev


def monthly_financial_report(db: Session, market_id: int, period_label: str | None = None) -> dict:
    """گزارش ماهانهٔ درآمد، هزینه، بازپرداخت و مانده به تفکیک حساب."""
    from sqlalchemy import func
    from app.models import Order, Payment, Refund, Settlement
    q = db.query(LedgerEntry.from_account, LedgerEntry.to_account,
                 func.sum(LedgerEntry.amount_rials)).filter(
        LedgerEntry.market_id == market_id,
        LedgerEntry.reversal_of.is_(None))
    if period_label:
        q = q.filter(func.strftime("%Y-%m", LedgerEntry.created_at) == period_label)
    rows = q.group_by(LedgerEntry.from_account, LedgerEntry.to_account).all()
    flows = [{"from": f, "to": t, "total": int(total or 0)} for f, t, total in rows]
    balances = {}
    for f, t, total in rows:
        balances[f] = balances.get(f, 0) - int(total or 0)
        balances[t] = balances.get(t, 0) + int(total or 0)
    settled = db.query(func.coalesce(func.sum(Settlement.commission_rials), 0)).filter(
        Settlement.market_id == market_id).scalar()
    refunded = db.query(func.coalesce(func.sum(Refund.amount_rials), 0)).join(
        Payment, Refund.payment_id == Payment.id).join(
        Order, Payment.order_id == Order.id).filter(
        Order.market_id == market_id, Refund.status == "refunded").scalar()
    return {"period": period_label or "all", "flows": flows, "balances": balances,
            "commission_total": int(settled or 0), "refund_total": int(refunded or 0)}
