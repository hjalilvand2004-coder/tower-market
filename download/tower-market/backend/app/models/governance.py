"""حکمرانی بازار — منشور نسخه‌دار، پروندهٔ اختلاف، تعارض منافع، محدودیت تعامل،
اقدامات انضباطی، ممیزی مشاهده، پیام ساختاریافته، بازخورد امن، مرکز رفاه و دفتر مالی.

اصول طراحی (سند نیازمندی‌ها):
- تغییر قوانین بعدی، خودکار روی سفارش قبلی اعمال نمی‌شود (snapshot مقررات در سفارش/پرونده).
- هیچ شخصی دربارهٔ اختلافی که در آن ذی‌نفع است تصمیم نهایی نمی‌گیرد.
- مدیریت برج بدون ضرورت عملیاتی و ثبت دلیل، اطلاعات خرید ساکنان را نمی‌بیند (ممیزی مشاهده).
- وجوه خریداران/فروشندگان از درآمد برج تفکیک می‌شود (دفتر مالی جدا).
"""
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import (
    CaseCategory, CasePriority, CaseStatus, FeedbackStatus, LedgerAccount,
    MessageTemplate, ModerationActionType, ModerationStatus, RestrictionStatus,
    WelfareCampaignStatus,
)


# ── ۳.۱ منشور رفتار و مقررات نسخه‌دار ──

class PolicyVersion(Base):
    """نسخهٔ مقررات — تغییر نسخه، خودکار بر پذیرش‌های قبلی یا سفارش‌های قبلی اعمال نمی‌شود."""
    __tablename__ = "policy_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int | None] = mapped_column(Integer, index=True)  # null = عمومی سامانه
    scope: Mapped[str] = mapped_column(String(40), index=True, nullable=False)  # conduct / financial / cancellation / welfare
    version_label: Mapped[str] = mapped_column(String(30), nullable=False)      # مثلاً 1.7.0
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    effective_from: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(Integer)


class PolicyAcceptance(Base):
    """پذیرش مقررات توسط کاربر — دامنهٔ پذیرش و زمان دقیق ذخیره می‌شود."""
    __tablename__ = "policy_acceptances"
    __table_args__ = (UniqueConstraint("user_id", "market_id", "policy_version_id", name="uq_policy_accept"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    market_id: Mapped[int | None] = mapped_column(Integer, index=True)
    policy_version_id: Mapped[int] = mapped_column(ForeignKey("policy_versions.id"), nullable=False)
    scope: Mapped[str] = mapped_column(String(40), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    ip: Mapped[str | None] = mapped_column(String(50))


# ── ۴ ماژول مستقل رسیدگی به اختلاف ──

class DisputeCase(Base, TimestampMixin):
    """پروندهٔ اختلاف مستقل از سفارش — در تمام مراحل قابل ثبت (پیش/حین/پس از تحویل)."""
    __tablename__ = "dispute_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)  # CASE-...
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)

    raised_by_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    against_user_id: Mapped[int | None] = mapped_column(Integer, index=True)
    against_seller_profile_id: Mapped[int | None] = mapped_column(Integer)

    order_id: Mapped[int | None] = mapped_column(Integer, index=True)        # اختیاری — گزارش رفتاری ممکن است سفارش نداشته باشد
    seller_order_id: Mapped[int | None] = mapped_column(Integer, index=True)

    category: Mapped[str] = mapped_column(String(30), nullable=False, index=True)  # financial/fulfillment/quality_safety/behavioral/privacy/management/abuse
    priority: Mapped[str] = mapped_column(String(20), default=CasePriority.normal, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    status: Mapped[str] = mapped_column(String(20), default=CaseStatus.submitted, nullable=False, index=True)
    policy_version_id: Mapped[int | None] = mapped_column(Integer)   # مقررات لاحق هنگام ثبت (snapshot)
    response_deadline: Mapped[datetime | None] = mapped_column(UTCDateTime())

    # نتیجهٔ نهایی
    outcome_note: Mapped[str | None] = mapped_column(Text)           # تصمیم مستند با دلیل
    refund_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # بازپرداخت مصوب
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    closed_by_id: Mapped[int | None] = mapped_column(Integer)

    final_verdict: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # پس از اعتراض، تصمیم مرحلهٔ دوم نهایی است


class CaseAssignment(Base):
    """تخصیص رسیدگی‌کنندهٔ فاقد تعارض منافع — سابقهٔ تخصیص حفظ می‌شود."""
    __tablename__ = "case_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("dispute_cases.id"), index=True, nullable=False)
    assignee_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(30), default="dispute_resolver", nullable=False)
    declared_conflict: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    conflict_note: Mapped[str | None] = mapped_column(Text)
    assigned_by_id: Mapped[int | None] = mapped_column(Integer)
    assigned_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(UTCDateTime())  # آزادسازی پس از تعارض/بازبینی


class CaseEvidence(Base):
    """ادعا، پاسخ و مدارک طرفین + پیام‌های رسیدگی‌کننده — زمان‌بندی قابل مشاهده برای طرفین."""
    __tablename__ = "case_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("dispute_cases.id"), index=True, nullable=False)
    author_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    author_role_label: Mapped[str | None] = mapped_column(String(30))  # complainant/respondent/resolver — بدون نام کامل در نمایش عمومی
    kind: Mapped[str] = mapped_column(String(20), default="message", nullable=False)  # message / document / decision_note
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_confidential: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # فقط رسیدگی‌کننده/ناظر
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class CaseDecision(Base):
    """تصمیم مستند با دلیل و مبنای مقرراتی — مبنای اعتراض."""
    __tablename__ = "case_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("dispute_cases.id"), index=True, nullable=False)
    decision_maker_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    decision: Mapped[str] = mapped_column(String(30), nullable=False)  # favor_complainant / favor_respondent / partial / dismissed
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    policy_basis: Mapped[str | None] = mapped_column(Text)             # مبنای مقرراتی
    refund_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    proposed_settlement: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class CaseAppeal(Base):
    """اعتراض به تصمیم — بررسی توسط مرجع مستقل مرحلهٔ دوم (ناظر)."""
    __tablename__ = "case_appeals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("dispute_cases.id"), index=True, nullable=False)
    appealant_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    decision_id: Mapped[int] = mapped_column(ForeignKey("case_decisions.id"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)  # pending / upheld / overturned
    reviewer_id: Mapped[int | None] = mapped_column(Integer)
    review_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class ConflictDeclaration(Base):
    """اظهار تعارض منافع — مواردی که سامانه نمی‌تواند خودش تشخیص دهد."""
    __tablename__ = "conflict_declarations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    declarant_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    scope: Mapped[str] = mapped_column(String(30), nullable=False)  # supplier / case / user / offer
    target_ref: Mapped[str | None] = mapped_column(String(120))     # نام تأمین‌کننده/شناسهٔ پرونده/کاربر
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


# ── ۳.۳ عدم تعامل مستقیم + ۴.۴ اقدامات پیشگیرانه متناسب ──

class InteractionRestriction(Base):
    """محدودیت تعامل دوطرفهٔ محرمانه — بدون نمایش عمومی؛ خرید جدید و پیام را محدود می‌کند."""
    __tablename__ = "interaction_restrictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_a_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_b_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    blocks_new_orders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    blocks_messages: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    force_intermediary_delivery: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=RestrictionStatus.active, nullable=False, index=True)
    until: Mapped[datetime | None] = mapped_column(UTCDateTime())
    created_by_id: Mapped[int] = mapped_column(Integer, nullable=False)
    reviewed_note: Mapped[str | None] = mapped_column(Text)   # سابقهٔ بازبینی
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class ModerationAction(Base, TimestampMixin):
    """اقدام انضباطی متناسب — از اخطار محرمانه تا تعلیق؛ تعلیق اضطراری موقت و سریعاً قابل بازبینی."""
    __tablename__ = "moderation_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    action_type: Mapped[str] = mapped_column(String(40), nullable=False)
    target_user_id: Mapped[int | None] = mapped_column(Integer, index=True)
    target_seller_profile_id: Mapped[int | None] = mapped_column(Integer, index=True)
    target_offer_id: Mapped[int | None] = mapped_column(Integer, index=True)
    case_id: Mapped[int | None] = mapped_column(Integer, index=True)   # اگر از پرونده صادر شده
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=ModerationStatus.active, nullable=False, index=True)
    is_emergency: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime())  # تعلیق موقت
    review_note: Mapped[str | None] = mapped_column(Text)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    revoked_by_id: Mapped[int | None] = mapped_column(Integer)
    created_by_id: Mapped[int] = mapped_column(Integer, nullable=False)


class SensitiveAccessLog(Base):
    """ممیزی مشاهدهٔ اطلاعات حساس — دیده‌شدن هم ثبت می‌شود، نه فقط تغییر."""
    __tablename__ = "sensitive_access_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int | None] = mapped_column(Integer, index=True)
    viewer_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    viewer_role: Mapped[str | None] = mapped_column(String(30))
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)   # order / case / delivery_contact / ledger
    entity_id: Mapped[int | None] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(300), nullable=False)       # دلیل عملیاتی اجباری
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


# ── ۳.۲ ارتباط کنترل‌شده (پیام ساختاریافته) ──

class StructuredMessage(Base):
    """پیام ساختاریافتهٔ مربوط به یک زیرسفارش — قالب ثابت، بدون انتشار شماره/واحد، محدودیت نرخ."""
    __tablename__ = "structured_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seller_order_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    sender_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    sender_side: Mapped[str] = mapped_column(String(10), nullable=False)  # buyer / seller
    template: Mapped[str] = mapped_column(String(40), nullable=False)     # کلید قالب ثابت
    body: Mapped[str | None] = mapped_column(Text)                        # توضیح اختیاری کوتاه
    reported: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # گزارش توسط گیرنده
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


# ── ۳.۴ بازخورد امن و ساختاریافته ──

class ProductFeedback(Base, TimestampMixin):
    """امتیاز ساختاریافتهٔ ۵ بُعدی — بدون انتشار نام کامل/واحد/موبایل خریدار (نام مستعار عمومی جدا از هویت)."""
    __tablename__ = "product_feedbacks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    order_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    seller_order_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    product_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    buyer_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)       # هویت فقط برای رسیدگی
    alias_label: Mapped[str] = mapped_column(String(40), nullable=False)             # نمایش عمومی: «همسایه ۱۲»
    score_match: Mapped[int] = mapped_column(Integer, nullable=False)                # مطابقت با مشخصات
    score_packaging: Mapped[int] = mapped_column(Integer, nullable=False)            # بسته‌بندی
    score_timeliness: Mapped[int] = mapped_column(Integer, nullable=False)           # زمان تحویل
    score_completeness: Mapped[int] = mapped_column(Integer, nullable=False)         # کامل بودن
    score_responsiveness: Mapped[int] = mapped_column(Integer, nullable=False)       # پاسخ‌گویی
    note: Mapped[str | None] = mapped_column(String(500))                            # متن کوتاه ساختاریافته
    seller_reply: Mapped[str | None] = mapped_column(String(500))                    # پاسخ حرفه‌ای فروشنده
    status: Mapped[str] = mapped_column(String(20), default=FeedbackStatus.published, nullable=False, index=True)
    hidden_reason: Mapped[str | None] = mapped_column(Text)                          # حذف/عدم انتشار با دلیل و مسیر اعتراض
    hidden_by_id: Mapped[int | None] = mapped_column(Integer)


# ── ۵.۱/۵.۲ تحویل: مغایرت و گزارش «تحویل ثبت‌شده ولی کالا دریافت نشده» ──

class DeliveryDiscrepancy(Base, TimestampMixin):
    """کسری/عدم تطابق/تحویل ثبت‌شدهٔ نادرست — بازپرداخت همان اقلام؛ حق اعتراض پس از کد تحویل باقی می‌ماند."""
    __tablename__ = "delivery_discrepancies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    seller_order_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    order_item_id: Mapped[int | None] = mapped_column(Integer, index=True)
    reported_by_id: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)  # not_received / partial / mismatch / damaged
    qty_missing: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    refund_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # بازپرداخت همان اقلام
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False)   # open / refunded / rejected
    resolved_by_id: Mapped[int | None] = mapped_column(Integer)
    resolution_note: Mapped[str | None] = mapped_column(Text)


# ── ۶ مرکز رفاه و خرید تجمیعی ──

class WelfareCampaign(Base, TimestampMixin):
    """کمپین خرید گروهی (پیش‌سفارش یا قرارداد تخفیف مستقیم) — همهٔ شرایط از پیش اعلام می‌شود."""
    __tablename__ = "welfare_campaigns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    campaign_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)  # WFC-...
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(30), default="pre_order", nullable=False)    # pre_order / direct_discount
    status: Mapped[str] = mapped_column(String(20), default=WelfareCampaignStatus.collecting, nullable=False, index=True)

    supplier_name: Mapped[str | None] = mapped_column(String(150))
    contract_manager_id: Mapped[int | None] = mapped_column(Integer)     # مسئول قرارداد
    min_quota: Mapped[int] = mapped_column(Integer, default=0, nullable=False)          # حد نصاب
    max_qty: Mapped[int | None] = mapped_column(Integer)
    deadline_at: Mapped[datetime | None] = mapped_column(UTCDateTime())  # مهلت مشارکت
    unit_price_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)        # قیمت قطعی
    price_formula_note: Mapped[str | None] = mapped_column(Text)                                # یا فرمول قیمت
    delivery_fee_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    tower_fee_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)         # سهم/کارمزد برج
    delivery_at: Mapped[datetime | None] = mapped_column(UTCDateTime())                         # زمان تحویل
    cancel_refund_policy: Mapped[str | None] = mapped_column(Text)                              # قواعد لغو و بازپرداخت
    quality_terms: Mapped[str | None] = mapped_column(Text)                                     # شرایط کیفیت/مرجوعی/ضمانت
    price_change_policy: Mapped[str | None] = mapped_column(Text)                               # برخورد با تغییر قیمت تأمین‌کننده
    shortage_policy: Mapped[str | None] = mapped_column(Text)                                   # برخورد با کسری
    benefit_note: Mapped[str | None] = mapped_column(Text)                                      # مبنای مقایسهٔ صرفه‌جویی (بدون ادعای بی‌مبنا)
    conflict_disclosure: Mapped[str | None] = mapped_column(Text)                               # افشای منافع برج/مسئول خرید
    selected_quote_id: Mapped[int | None] = mapped_column(Integer)                              # استعلام انتخاب‌شده + دلیل ثبت‌شده
    selection_reason: Mapped[str | None] = mapped_column(Text)

    quota_progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)             # تحقق حد نصاب — بدون نام مشارکت‌کنندگان
    created_by_id: Mapped[int | None] = mapped_column(Integer)


class CampaignCommitment(Base):
    """تعهد/سفارش ساکن در کمپین — حد نصاب فقط تعداد را نشان می‌دهد، نه نام‌ها."""
    __tablename__ = "campaign_commitments"
    __table_args__ = (UniqueConstraint("campaign_id", "user_id", name="uq_campaign_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("welfare_campaigns.id"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)  # snapshot قیمت هنگام تعهد
    paid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    refunded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allocated_batch_ref: Mapped[str | None] = mapped_column(String(120))       # ارتباط تخصیص به محمولهٔ تأمین‌کننده
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class SupplierQuote(Base):
    """پیشنهاد تأمین‌کننده — مقایسهٔ مستند؛ «ارزان‌ترین» فقط با مبنای مقایسهٔ معتبر."""
    __tablename__ = "supplier_quotes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campaign_id: Mapped[int | None] = mapped_column(Integer, index=True)       # null = استعلام مستقل
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    supplier_name: Mapped[str] = mapped_column(String(150), nullable=False)
    item_title: Mapped[str] = mapped_column(String(220), nullable=False)
    unit_price_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    tier_prices: Mapped[dict | None] = mapped_column(JSON)                     # قیمت پلکانی
    valid_until: Mapped[datetime | None] = mapped_column(UTCDateTime())        # اعتبار قیمت
    delivery_days: Mapped[int | None] = mapped_column(Integer)
    return_terms: Mapped[str | None] = mapped_column(Text)
    cert_note: Mapped[str | None] = mapped_column(Text)                        # بچ/گواهی کیفیت در صورت نیاز
    evaluated_by_id: Mapped[int | None] = mapped_column(Integer)
    eval_price_score: Mapped[int | None] = mapped_column(Integer)
    eval_quality_score: Mapped[int | None] = mapped_column(Integer)
    eval_note: Mapped[str | None] = mapped_column(Text)                        # ثبت دلیل ارزیابی
    gift_declared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # منع هدیه اعلام‌نشده
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class GoodsReceipt(Base):
    """دریافت محمولهٔ تجمیعی، ثبت کسری و تخصیص به ساکنان — از سفارش‌های خرد جدا اما قابل ردیابی."""
    __tablename__ = "goods_receipts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    campaign_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    batch_ref: Mapped[str | None] = mapped_column(String(120))                 # بچ/لات تأمین‌کننده
    qty_expected: Mapped[int] = mapped_column(Integer, nullable=False)
    qty_received: Mapped[int] = mapped_column(Integer, nullable=False)
    shortage_note: Mapped[str | None] = mapped_column(Text)
    quality_note: Mapped[str | None] = mapped_column(Text)                     # نتیجهٔ کنترل کیفیت
    received_by_id: Mapped[int] = mapped_column(Integer, nullable=False)
    received_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


# ── ۷ درآمد شفاف و کنترل مالی ──

class LedgerEntry(Base):
    """دفتر مالی جدا — وجوه خریداران، بدهی فروشندگان و درآمد برج حساب‌های مستقل‌اند.
    ثبت دوطرفه؛ اصلاح فقط با سند معکوس (نه حذف سابقه)."""
    __tablename__ = "ledger_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    entry_group: Mapped[str] = mapped_column(String(40), index=True, nullable=False)  # شناسهٔ رویداد (پرداخت/تسویه/بازپرداخت/کمپین)
    from_account: Mapped[str] = mapped_column(String(30), nullable=False)
    to_account: Mapped[str] = mapped_column(String(30), nullable=False)
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    note: Mapped[str | None] = mapped_column(String(300))
    entity_type: Mapped[str | None] = mapped_column(String(30))   # order / settlement / refund / campaign / moderation
    entity_id: Mapped[int | None] = mapped_column(Integer)
    reversal_of: Mapped[int | None] = mapped_column(Integer)      # سند معکوسِ کدام ثبت
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class FundUsageResolution(Base):
    """مصوبهٔ استفاده از درآمد برج — روش تخصیص مصوب و روشن، نه سلیقه‌ای."""
    __tablename__ = "fund_usage_resolutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    usage_note: Mapped[str | None] = mapped_column(Text)               # مثلاً کاهش شارژ + روش تخصیص
    approver_ids: Mapped[dict | None] = mapped_column(JSON)            # تأییدکننده‌ها (دو نفره برای حساس)
    period_label: Mapped[str | None] = mapped_column(String(30))
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
