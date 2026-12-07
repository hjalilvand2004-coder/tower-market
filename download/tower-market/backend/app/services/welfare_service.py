"""مرکز رفاه و خرید تجمیعی برج — دو مدل کم‌ریسک اولویت‌دار: پیش‌سفارش و قرارداد تخفیف مستقیم.

- حد نصاب فقط تعداد را نشان می‌دهد؛ نام مشارکت‌کنندگان عمومی نیست.
- اگر حد نصاب حاصل نشد، وجوه طبق شرایط از پیش اعلام‌شده برمی‌گردد و سهم برج شناسایی نمی‌شود.
- تغییر قیمت تأمین‌کننده بدون رضایت لازم، اجرا نمی‌شود.
- استعلام رقابتی مستند: ثبت دلیل انتخاب، ارزیابی و منع هدیهٔ اعلام‌نشده.
"""
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (
    CampaignCommitment, CasePriority, GoodsReceipt, LedgerAccount, Membership,
    MembershipStatus, SupplierQuote, User, WelfareCampaign, WelfareCampaignStatus,
)
from app.services import audit_service, governance_service, notification_service


def require_welfare_officer(db: Session, market_id: int, user: User) -> None:
    ok = user.is_super_admin
    if not ok:
        from app.models import MarketRole, RoleAssignment
        ok = db.query(RoleAssignment).filter(
            RoleAssignment.market_id == market_id, RoleAssignment.user_id == user.id,
            RoleAssignment.is_active == True,  # noqa: E712
            RoleAssignment.role.in_([MarketRole.market_admin, "welfare_manager"])).first() is not None
    if not ok:
        raise PermissionDenied("این عملیات نیازمند نقش مسئول خرید تجمیعی یا مدیر برج است")


def create_campaign(db: Session, market_id: int, creator: User, *, title: str, model: str,
                    min_quota: int, unit_price_rials: int, description: str | None = None,
                    max_qty: int | None = None, deadline_hours: int = 72,
                    tower_fee_rials: int = 0, delivery_fee_rials: int = 0,
                    cancel_refund_policy: str | None = None,
                    quality_terms: str | None = None, price_change_policy: str | None = None,
                    shortage_policy: str | None = None, benefit_note: str | None = None,
                    conflict_disclosure: str | None = None) -> WelfareCampaign:
    require_welfare_officer(db, market_id, creator)
    if model not in {"pre_order", "direct_discount"}:
        raise ValidationError("مدل کمپین باید pre_order یا direct_discount باشد")
    if not title or len(title.strip()) < 3:
        raise ValidationError("عنوان کمپین الزامی است")
    if min_quota <= 0 or unit_price_rials <= 0:
        raise ValidationError("حد نصاب و قیمت باید مثبت باشند")
    seq = db.query(WelfareCampaign).filter(WelfareCampaign.market_id == market_id).count() + 1
    c = WelfareCampaign(market_id=market_id, campaign_number=f"WFC-{seq:04d}", title=title.strip(),
                        description=description, model=model, min_quota=min_quota,
                        max_qty=max_qty, unit_price_rials=unit_price_rials,
                        tower_fee_rials=max(0, tower_fee_rials), delivery_fee_rials=max(0, delivery_fee_rials),
                        deadline_at=now_utc() + timedelta(hours=max(1, deadline_hours)),
                        cancel_refund_policy=cancel_refund_policy, quality_terms=quality_terms,
                        price_change_policy=price_change_policy, shortage_policy=shortage_policy,
                        benefit_note=benefit_note, conflict_disclosure=conflict_disclosure,
                        created_by_id=creator.id)
    db.add(c)
    db.flush()
    audit_service.log_action(db, action="welfare.campaign_create", market_id=market_id, actor=creator,
                             entity_type="welfare_campaign", entity_id=c.id)
    return c


def add_quote(db: Session, market_id: int, officer: User, *, campaign_id: int | None,
              supplier_name: str, item_title: str, unit_price_rials: int,
              valid_days: int = 7, delivery_days: int | None = None,
              return_terms: str | None = None, tier_prices: dict | None = None,
              cert_note: str | None = None) -> SupplierQuote:
    """ثبت پیشنهاد تأمین‌کننده — قیمت پلکانی و مدت اعتبار نگه‌داشته می‌شود."""
    require_welfare_officer(db, market_id, officer)
    if campaign_id is not None and db.get(WelfareCampaign, campaign_id) is None:
        raise NotFound("کمپین یافت نشد")
    q = SupplierQuote(campaign_id=campaign_id, market_id=market_id,
                      supplier_name=supplier_name.strip(), item_title=item_title.strip(),
                      unit_price_rials=max(0, unit_price_rials), tier_prices=tier_prices,
                      valid_until=now_utc() + timedelta(days=max(1, valid_days)),
                      delivery_days=delivery_days, return_terms=return_terms, cert_note=cert_note)
    db.add(q)
    db.flush()
    return q


def evaluate_quote(db: Session, market_id: int, officer: User, quote_id: int, *,
                   price_score: int, quality_score: int, note: str,
                   gift_declared: bool = False) -> SupplierQuote:
    """ارزیابی مستند پیشنهاد — ثبت دلیل؛ هدیه/منفعت شخصی باید اعلام شود."""
    require_welfare_officer(db, market_id, officer)
    q = db.get(SupplierQuote, quote_id)
    if q is None or q.market_id != market_id:
        raise NotFound("پیشنهاد یافت نشد")
    q.evaluated_by_id = officer.id
    q.eval_price_score = max(0, min(5, price_score))
    q.eval_quality_score = max(0, min(5, quality_score))
    q.eval_note = note
    q.gift_declared = bool(gift_declared)
    db.flush()
    audit_service.log_action(db, action="welfare.quote_evaluated", market_id=market_id,
                             actor=officer, entity_type="supplier_quote", entity_id=q.id)
    return q


def approve_campaign(db: Session, market_id: int, officer: User, campaign_id: int, *,
                     selected_quote_id: int, selection_reason: str,
                     conflict_disclosure: str) -> WelfareCampaign:
    """تأیید کمپین: انتخاب مستند تأمین‌کننده + افشای منافع الزامی."""
    require_welfare_officer(db, market_id, officer)
    c = db.get(WelfareCampaign, campaign_id)
    if c is None or c.market_id != market_id:
        raise NotFound("کمپین یافت نشد")
    if c.status not in (WelfareCampaignStatus.collecting, WelfareCampaignStatus.evaluating):
        raise Conflict("کمپین در وضعیت قابل تأیید نیست")
    quote = db.get(SupplierQuote, selected_quote_id)
    if quote is None or quote.campaign_id != c.id:
        raise NotFound("استعلام انتخاب‌شده متعلق به این کمپین نیست")
    if not selection_reason or len(selection_reason.strip()) < 10:
        raise ValidationError("ثبت دلیل انتخاب تأمین‌کننده الزامی است")
    if not conflict_disclosure or len(conflict_disclosure.strip()) < 5:
        raise ValidationError("افشای منافع برج/مسئول خرید الزامی است")
    c.selected_quote_id = selected_quote_id
    c.selection_reason = selection_reason.strip()
    c.conflict_disclosure = conflict_disclosure.strip()
    c.supplier_name = quote.supplier_name
    c.unit_price_rials = quote.unit_price_rials
    c.status = WelfareCampaignStatus.ordering
    db.flush()
    audit_service.log_action(db, action="welfare.campaign_approved", market_id=market_id,
                             actor=officer, entity_type="welfare_campaign", entity_id=c.id,
                             after={"quote": selected_quote_id})
    return c


def commit(db: Session, campaign_id: int, user: User, *, qty: int) -> CampaignCommitment:
    """تعهد ساکن (غیرالزام‌آور در جمع‌آوری؛ الزام‌آور پس از تأیید) — با گِیت پذیرش مقررات رفاه."""
    c = db.get(WelfareCampaign, campaign_id)
    if c is None:
        raise NotFound("کمپین یافت نشد")
    if c.status not in (WelfareCampaignStatus.collecting, WelfareCampaignStatus.ordering):
        raise Conflict("کمپین در وضعیت پذیرش مشارکت نیست")
    if c.deadline_at and c.deadline_at < now_utc():
        raise Conflict("مهلت مشارکت به پایان رسیده است")
    if qty <= 0:
        raise ValidationError("تعداد باید مثبت باشد")
    if c.max_qty is not None and c.quota_progress + qty > c.max_qty:
        raise Conflict("سقف کل کمپین با این مشارکت رد می‌شود")
    missing = governance_service.ensure_policy_accepted(db, c.market_id, user, ["welfare"])
    if missing:
        raise Conflict("برای مشارکت در کمپین، پذیرش مقررات مرکز رفاه الزامی است")
    member = db.query(Membership).filter(Membership.market_id == c.market_id,
                                         Membership.user_id == user.id,
                                         Membership.status == MembershipStatus.active).first()
    if member is None:
        raise PermissionDenied("فقط اعضای فعال برج امکان مشارکت دارند")
    cm = db.query(CampaignCommitment).filter(CampaignCommitment.campaign_id == c.id,
                                             CampaignCommitment.user_id == user.id).first()
    if cm is None:
        cm = CampaignCommitment(campaign_id=c.id, user_id=user.id, qty=0,
                                unit_price_rials=c.unit_price_rials)
        db.add(cm)
    cm.qty += qty
    cm.unit_price_rials = c.unit_price_rials  # قیمت لحظهٔ تعهد — تغییر بعدی بدون رضایت اعمال نمی‌شود
    c.quota_progress += qty
    db.flush()
    return cm


def pay_commitment(db: Session, campaign_id: int, user: User) -> CampaignCommitment:
    """پرداخت وجه تعهد — دو ثبت دفتر: buyer_funds → campaign_escrow (وجه از درآمد برج جداست)."""
    c = db.get(WelfareCampaign, campaign_id)
    if c is None:
        raise NotFound("کمپین یافت نشد")
    cm = db.query(CampaignCommitment).filter(CampaignCommitment.campaign_id == c.id,
                                             CampaignCommitment.user_id == user.id).first()
    if cm is None:
        raise NotFound("تعهدی برای شما ثبت نشده است")
    if cm.paid:
        raise Conflict("پرداخت قبلاً انجام شده است")
    total = cm.qty * (cm.unit_price_rials + c.delivery_fee_rials)
    cm.paid = True
    governance_service.post_entry(
        db, c.market_id, group=f"campaign:{c.campaign_number}",
        from_account=LedgerAccount.buyer_funds, to_account=LedgerAccount.campaign_escrow,
        amount=total, note=f"پرداخت مشارکت کمپین {c.campaign_number}",
        entity_type="campaign", entity_id=c.id, actor_id=user.id)
    db.flush()
    return cm


def cancel_unmet(db: Session, campaign_id: int, officer: User) -> WelfareCampaign:
    """حد نصاب حاصل نشد → لغو و بازگشت وجوه طبق شرایط از پیش اعلام‌شده؛ سهم برج شناسایی نمی‌شود."""
    c = db.get(WelfareCampaign, campaign_id)
    if c is None:
        raise NotFound("کمپین یافت نشد")
    require_welfare_officer(db, c.market_id, officer)
    if c.status not in (WelfareCampaignStatus.collecting, WelfareCampaignStatus.ordering):
        raise Conflict("کمپین قابل لغو نیست")
    if c.quota_progress >= c.min_quota:
        raise Conflict("حد نصاب حاصل شده است؛ لغو طبق قواعد لغو کمپین مصوب انجام می‌شود")
    g = f"campaign:{c.campaign_number}"
    for cm in db.query(CampaignCommitment).filter(CampaignCommitment.campaign_id == c.id,
                                                  CampaignCommitment.paid == True,  # noqa: E712
                                                  CampaignCommitment.refunded == False).all():  # noqa: E712
        total = cm.qty * (cm.unit_price_rials + c.delivery_fee_rials)
        cm.refunded = True
        governance_service.post_entry(db, c.market_id, group=g + ":refund",
                                      from_account=LedgerAccount.campaign_escrow,
                                      to_account=LedgerAccount.buyer_funds, amount=total,
                                      note=f"بازگشت وجه کمپین ناتمام {c.campaign_number}",
                                      entity_type="campaign", entity_id=c.id, actor_id=officer.id)
        notification_service.notify(db, cm.user_id, type="campaign.refunded", market_id=c.market_id,
                                    title="کمپین به حد نصاب نرسید",
                                    body="مبلغ پرداختی شما طبق شرایط اعلام‌شده بازگردانده شد.")
    c.status = WelfareCampaignStatus.cancelled
    db.flush()
    audit_service.log_action(db, action="welfare.campaign_cancelled", market_id=c.market_id,
                             actor=officer, entity_type="welfare_campaign", entity_id=c.id,
                             after={"quota": c.quota_progress, "min": c.min_quota})
    return c


def goods_receipt(db: Session, campaign_id: int, officer: User, *, qty_expected: int,
                  qty_received: int, batch_ref: str | None = None,
                  shortage_note: str | None = None, quality_note: str | None = None) -> GoodsReceipt:
    """دریافت، کنترل کیفیت و ثبت کسری محمولهٔ تجمیعی."""
    c = db.get(WelfareCampaign, campaign_id)
    if c is None:
        raise NotFound("کمپین یافت نشد")
    require_welfare_officer(db, c.market_id, officer)
    if c.status != WelfareCampaignStatus.ordering:
        raise Conflict("دریافت کالا فقط پس از ثبت سفارش کمپین مجاز است")
    gr = GoodsReceipt(campaign_id=c.id, batch_ref=batch_ref, qty_expected=qty_expected,
                      qty_received=qty_received, shortage_note=shortage_note,
                      quality_note=quality_note, received_by_id=officer.id)
    db.add(gr)
    if qty_received >= qty_expected:
        c.status = WelfareCampaignStatus.fulfilled
        # شناسایی سهم/کارمزد برج فقط پس از تحقق — دو ثبت مستند
        fee_total = c.quota_progress * c.tower_fee_rials
        if fee_total > 0:
            governance_service.post_entry(db, c.market_id, group=f"campaign:{c.campaign_number}:fee",
                                          from_account=LedgerAccount.campaign_escrow,
                                          to_account=LedgerAccount.tower_revenue, amount=fee_total,
                                          note=f"کارمزد مصوب کمپین {c.campaign_number}",
                                          entity_type="campaign", entity_id=c.id, actor_id=officer.id)
    db.flush()
    audit_service.log_action(db, action="welfare.goods_receipt", market_id=c.market_id, actor=officer,
                             entity_type="welfare_campaign", entity_id=c.id,
                             after={"expected": qty_expected, "received": qty_received})
    return gr


def allocate(db: Session, campaign_id: int, user_id: int, batch_ref: str | None) -> CampaignCommitment:
    """تخصیص محموله به ساکن — ارتباط هر ساکن با محمولهٔ تأمین‌کننده حفظ می‌شود."""
    c = db.get(WelfareCampaign, campaign_id)
    if c is None:
        raise NotFound("کمپین یافت نشد")
    cm = db.query(CampaignCommitment).filter(CampaignCommitment.campaign_id == c.id,
                                             CampaignCommitment.user_id == user_id).first()
    if cm is None:
        raise NotFound("تعهدی برای این ساکن یافت نشد")
    cm.allocated_batch_ref = batch_ref
    db.flush()
    notification_service.notify(db, user_id, type="campaign.allocated", market_id=c.market_id,
                                title="کالای کمپین برای شما تخصیص یافت",
                                body="زمان دریافت از محل تحویل مرکزی را هماهنگ کنید.")
    return cm


def campaign_public_view(c: WelfareCampaign, quotes_count: int = 0) -> dict:
    """نمای عمومی کمپین — تحقق حد نصاب بدون نام مشارکت‌کنندگان."""
    return {
        "id": c.id, "campaign_number": c.campaign_number, "title": c.title,
        "description": c.description, "model": c.model, "status": c.status,
        "min_quota": c.min_quota, "quota_progress": c.quota_progress,
        "max_qty": c.max_qty, "deadline_at": c.deadline_at,
        "unit_price_rials": c.unit_price_rials, "delivery_fee_rials": c.delivery_fee_rials,
        "tower_fee_rials": c.tower_fee_rials, "delivery_at": c.delivery_at,
        "cancel_refund_policy": c.cancel_refund_policy, "quality_terms": c.quality_terms,
        "price_change_policy": c.price_change_policy, "shortage_policy": c.shortage_policy,
        "benefit_note": c.benefit_note, "conflict_disclosure": c.conflict_disclosure,
        "supplier_name": c.supplier_name, "selection_reason": c.selection_reason,
        "quotes_count": quotes_count,
    }


def _market_of(db: Session, campaign_id: int) -> int:
    c = db.get(WelfareCampaign, campaign_id)
    if c is None:
        raise NotFound("کمپین یافت نشد")
    return c.market_id
