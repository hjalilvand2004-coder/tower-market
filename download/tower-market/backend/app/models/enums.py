"""همهٔ وضعیت‌ها و نقش‌ها — به‌صورت رشته ذخیره می‌شود تا خوانا بماند."""
from enum import StrEnum


class MembershipStatus(StrEnum):
    pending = "pending"
    active = "active"
    rejected = "rejected"
    suspended = "suspended"
    terminated = "terminated"


class MarketRole(StrEnum):
    buyer = "buyer"
    seller = "seller"
    market_admin = "market_admin"
    delivery_agent = "delivery_agent"


class SellerProfileStatus(StrEnum):
    draft = "draft"
    pending = "pending"
    approved = "approved"
    suspended = "suspended"
    rejected = "rejected"


class OfferStatus(StrEnum):
    draft = "draft"
    pending_review = "pending_review"
    approved = "approved"
    active = "active"
    rejected = "rejected"
    paused = "paused"
    suspended = "suspended"
    ended = "ended"


class ApprovalType(StrEnum):
    seller_application = "seller_application"
    offer = "offer"
    offer_change = "offer_change"


class ApprovalStatus(StrEnum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"


class SupplySource(StrEnum):
    seller_own = "seller_own"          # موجودی شخصی فروشنده
    supply_chain = "supply_chain"      # تأمین از زنجیرهٔ تأمین موجود


class SupplyItemStatus(StrEnum):
    auto_reserve = "auto_reserve"      # از موجودی شخصی رزرو شد
    pending_supply = "pending_supply"  # درخواست تأمین ثبت شد
    supplied = "supplied"
    failed = "failed"


class ReservationStatus(StrEnum):
    reserved = "reserved"
    consumed = "consumed"
    released = "released"


class CartStatus(StrEnum):
    active = "active"
    converted = "converted"


class OrderStatus(StrEnum):
    pending_payment = "pending_payment"
    paid = "paid"
    processing = "processing"
    completed = "completed"
    cancelled = "cancelled"
    expired = "expired"


class PaymentStatus(StrEnum):
    pending = "pending"
    success = "success"
    failed = "failed"
    expired = "expired"
    partially_refunded = "partially_refunded"
    refunded = "refunded"


class RefundStatus(StrEnum):
    pending = "pending"
    refunded = "refunded"
    failed = "failed"


class SettlementStatus(StrEnum):
    pending = "pending"
    settled = "settled"


class SellerOrderStatus(StrEnum):
    pending_accept = "pending_accept"
    accepted = "accepted"
    preparing = "preparing"
    ready = "ready"
    delivered = "delivered"
    rejected = "rejected"
    cancelled = "cancelled"


class DeliveryMethod(StrEnum):
    door = "door"        # تحویل درب واحد
    lobby = "lobby"      # لابی یا محل تعیین‌شده
    pickup = "pickup"    # دریافت از فروشنده
    agent = "agent"      # تحویل توسط نماینده


class DeliveryStatus(StrEnum):
    pending = "pending"
    assigned = "assigned"
    picked = "picked"
    delivered = "delivered"
    failed = "failed"


class DisputeStatus(StrEnum):
    open = "open"
    resolved = "resolved"
    rejected = "rejected"


class IntegrationEventStatus(StrEnum):
    pending = "pending"
    sent = "sent"
    failed = "failed"
    dead = "dead"          # صف رسیدگی به پیام‌های ناموفق (DLQ)
    received = "received"
    processed = "processed"


class IntegrationDirection(StrEnum):
    outbound = "outbound"  # بازار → زنجیرهٔ تأمین
    inbound = "inbound"    # زنجیرهٔ تأمین → بازار


class ProductSource(StrEnum):
    local = "local"
    supply_chain = "supply_chain"


# ── حکمرانی نسخهٔ ۱٫۷ ──

class MarketRoleExtended(StrEnum):
    dispute_resolver = "dispute_resolver"    # رسیدگی‌کنندهٔ اختلاف
    finance_officer = "finance_officer"      # مسئول مالی
    auditor = "auditor"                      # ناظر/بازرس
    welfare_manager = "welfare_manager"      # مسئول خرید تجمیعی/رفاه


class CaseCategory(StrEnum):
    financial = "financial"            # بازپرداخت ناقص، مبلغ اشتباه، تسویهٔ نامشخص
    fulfillment = "fulfillment"        # عدم پذیرش، تأخیر، کسری یا عدم تحویل
    quality_safety = "quality_safety"  # خرابی، عدم تطابق، آلودگی، کالای غیرمجاز
    behavioral = "behavioral"          # توهین، فشار، مزاحمت یا تهدید
    privacy = "privacy"                # انتشار واحد، شماره تماس یا اطلاعات خرید
    management = "management"          # جانبداری، تبعیض یا تعارض منافع
    abuse = "abuse"                    # نظر جعلی، سفارش صوری، دور زدن مجوز فروش


class CasePriority(StrEnum):
    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"


class CaseStatus(StrEnum):
    submitted = "submitted"                      # ثبت پرونده
    triaged = "triaged"                          # دسته‌بندی و تعیین فوریت
    assigned = "assigned"                        # تخصیص به رسیدگی‌کنندهٔ فاقد تعارض
    awaiting_response = "awaiting_response"      # دریافت پاسخ و مدارک طرفین
    settlement_proposed = "settlement_proposed"  # پیشنهاد حل‌وفصل
    decided = "decided"                          # تصمیم مستند
    appealed = "appealed"                        # اعتراض ثبت شده
    second_review = "second_review"              # بررسی مستقل مرحلهٔ دوم
    closed = "closed"                            # بسته‌شدن پس از اجرای نتیجه


class FeedbackStatus(StrEnum):
    published = "published"
    hidden = "hidden"                  # حذف با دلیل و مسیر اعتراض


class MessageTemplate(StrEnum):
    when_delivery = "when_delivery"                # سفارش را چه زمانی تحویل می‌دهید؟
    damaged = "damaged"                            # کالا ناقص است
    mismatch = "mismatch"                          # کالا با مشخصات مطابقت ندارد
    change_delivery_time = "change_delivery_time"  # درخواست تغییر زمان تحویل
    cancel_request = "cancel_request"              # درخواست لغو دارم
    escalate_support = "escalate_support"          # ارجاع به پشتیبانی


class ModerationActionType(StrEnum):
    confidential_warning = "confidential_warning"                  # اخطار محرمانه
    require_intermediary_delivery = "require_intermediary_delivery"  # الزام تحویل واسطه‌ای
    restrict_messaging = "restrict_messaging"                      # محدودیت موقت پیام‌رسانی
    pause_offer = "pause_offer"                                    # توقف یک عرضهٔ مشخص
    suspend_selling = "suspend_selling"                            # محدودیت موقت فروشندگی
    suspend_market = "suspend_market"                              # تعلیق بازار
    revoke_seller = "revoke_seller"                                # لغو مجوز فروش پس از رسیدگی
    emergency_suspension = "emergency_suspension"                  # تعلیق اضطراری (موقت و قابل بازبینی)


class ModerationStatus(StrEnum):
    active = "active"
    revoked = "revoked"
    expired = "expired"


class RestrictionStatus(StrEnum):
    active = "active"
    revoked = "revoked"


class WelfareCampaignStatus(StrEnum):
    draft = "draft"
    collecting = "collecting"            # جمع‌آوری تقاضای غیرالزام‌آور
    evaluating = "evaluating"            # استعلام و ارزیابی
    approved = "approved"                # تأیید کمپین + افشای منافع
    ordering = "ordering"                # ثبت سفارش/تعهد
    fulfilled = "fulfilled"              # دریافت، کنترل، تخصیص و تحویل
    cancelled = "cancelled"              # حد نصاب حاصل نشد → بازگشت وجوه طبق شرایط


class LedgerAccount(StrEnum):
    buyer_funds = "buyer_funds"          # وجوه متعلق به خریداران
    seller_payables = "seller_payables"  # بدهی به فروشندگان
    escrow = "escrow"                    # وجه در جریان رسیدگی/تحویل
    tower_revenue = "tower_revenue"      # درآمد مصوب برج (جدا از وجوه فوق)
    campaign_escrow = "campaign_escrow"  # وجه کمپین‌های رفاهی
    external_bank = "external_bank"      # حساب بیرونی (درگاه/بانک)
    node_service_revenue = "node_service_revenue"  # درآمد خدمت گره عملیاتی — ردیف مستقل از کمیسیون برج (v1.13)


# ── گره انجام سفارش و نگهداری — نسخهٔ ۱٫۱۳ ──

class NodeService(StrEnum):
    delivery_point = "delivery_point"          # نقطه تحویل — بسته آماده را می‌گیرد و به خریدار می‌دهد
    custody = "custody"                        # نگهدارنده موقت — کالا تا فروش/دریافت نگهداری می‌شود
    in_person_sales = "in_person_sales"        # عامل فروش حضوری — فروش کالای فروشنده در فروشگاه
    welfare_distribution = "welfare_distribution"  # نقطه توزیع خرید تجمیعی


class NodeFeePayer(StrEnum):
    seller = "seller"  # از تسویهٔ فروشنده کسر می‌شود
    buyer = "buyer"    # پیش از پرداخت به خریدار افشا و در مبلغ سفارش محاسبه می‌شود


class NodeFeeMode(StrEnum):
    fixed = "fixed"      # مبلغ ثابت بابت خدمت
    percent = "percent"  # درصد از خالص اقلام گروه با سقف مصوب


class AgreementStatus(StrEnum):
    active = "active"                # پذیرفته‌شده و معتبر برای سفارش‌های جدید
    terminated = "terminated"        # متوقف‌شده — فقط برای سفارش‌های بازِ پیش از توقف معتبر است
    superseded = "superseded"        # با نسخهٔ تازه‌تر جایگزین شده


class GroupStatus(StrEnum):
    pending = "pending"          # در انتظار اجرا
    preparing = "preparing"      # فروشنده/گره در حال آماده‌سازی این گروه
    ready = "ready"              # آمادهٔ دریافت خریدار در گره (کد دریافت فعال)
    delivered = "delivered"      # تحویل‌شده با کد
    cancelled = "cancelled"      # لغو گروه — بقیهٔ گروه‌ها بی‌تأثیر
    failed = "failed"            # شکست اجرا (با دلیل)


class MovementType(StrEnum):
    send_to_node = "send_to_node"        # ارسال از فروشنده به گره
    return_to_seller = "return_to_seller"  # عودت به فروشنده


class MovementStatus(StrEnum):
    in_transit = "in_transit"    # در مسیر — نه در مبدا قابل‌فروش است نه در مقصد
    confirmed = "confirmed"      # دریافت تأیید شد (با ثبت کسری در صورت وجود)
    rejected = "rejected"        # دریافت رد شد — کالا به موجودی فروشنده برمی‌گردد
    cancelled = "cancelled"      # لغو ارسال در مسیر — برگشت به مبدا


class CustodyEventType(StrEnum):
    receive = "receive"                  # دریافت سالم در گره
    shortage = "shortage"                # کسری هنگام دریافت — منتسب به بازهٔ حمل
    count = "count"                      # شمارش دوره‌ای — مغایرت برای بررسی انسانی
    return_to_owner = "return_to_owner"  # عودت به فروشنده
    deliver_out = "deliver_out"          # خروج با تحویل به خریدار
    quarantine = "quarantine"            # جداسازی کالای مشکوک تا بررسی
    release_quarantine = "release_quarantine"  # بازگشت از قرنطینه پس از بررسی


# ── رشد و مشارکت نسخهٔ ۱٫۹ — اعتبار چندبعدی، ارتقای مرحله‌ای، نظرسنجی ──

class ReputationDimension(StrEnum):
    sales_performance = "sales_performance"                # عملکرد فروشندگی
    purchase_performance = "purchase_performance"          # عملکرد خرید
    executive_cooperation = "executive_cooperation"        # همکاری اجرایی
    collective_participation = "collective_participation"  # مشارکت جمعی
    professional_qualification = "professional_qualification"  # صلاحیت تخصصی


class ScoreStatus(StrEnum):
    insufficient_data = "insufficient_data"  # داده ناکافی — معادل رتبهٔ ضعیف نیست
    active = "active"
    suspended = "suspended"                  # تعلیق موقت در پی رسیدگی/محدودیت اضطراری


class AppealStatus(StrEnum):
    open = "open"
    accepted = "accepted"
    rejected = "rejected"


class SellerLevel(StrEnum):
    trial = "trial"                        # فروشندهٔ آزمایشی
    verified = "verified"                  # فروشندهٔ تأییدشده
    experienced = "experienced"            # فروشندهٔ باتجربه
    welfare_partner = "welfare_partner"    # همکار رفاهی (مجری کمپین)
    selected_partner = "selected_partner"  # شریک منتخب (قراردادی، بین‌برجی پس از بررسی مستقل)


class PromotionStatus(StrEnum):
    submitted = "submitted"
    in_review = "in_review"
    approved = "approved"
    rejected = "rejected"
    withdrawn = "withdrawn"


class CapabilityKey(StrEnum):
    """توان‌های پرریسک — فقط با انتصاب رسمی فعال می‌شوند، نه با امتیاز."""
    withdrawal = "withdrawal"                    # برداشت وجه
    settlement_approval = "settlement_approval"  # تأیید تسویه
    arbitration = "arbitration"                  # داوری اختلاف
    private_data_access = "private_data_access"  # مشاهدهٔ اطلاعات خصوصی ساکنان
    supplier_selection = "supplier_selection"    # انتخاب تأمین‌کننده
    rules_change = "rules_change"                # تغییر قوانین بازار
    score_adjustment = "score_adjustment"        # اصلاح دستی امتیاز (با دلیل و ممیزی)


class SurveyKind(StrEnum):
    consultative = "consultative"                  # نظرسنجی مشورتی — نتیجه الزام‌آور نیست
    prioritization = "prioritization"              # اولویت‌بندی پروژه‌ها/خرید رفاهی
    interest_declaration = "interest_declaration"  # اعلام علاقه‌مندی برای کمپین
    formal_vote = "formal_vote"                    # رأی‌گیری رسمی طبق قواعد مصوب


class SurveyStatus(StrEnum):
    draft = "draft"
    open = "open"
    closed = "closed"
    published = "published"


class SurveyConfidentiality(StrEnum):
    identified = "identified"      # پاسخ مشخص — هویت برای مخاطبان تعیین‌شده قابل مشاهده
    confidential = "confidential"  # محرمانه — هویت هست اما فقط اشخاص مجاز می‌بینند (با ممیزی)
    anonymous = "anonymous"        # ناشناس — ارتباط هویت و پاسخ در معماری تفکیک می‌شود


class SurveyQuestionType(StrEnum):
    single_choice = "single_choice"
    multi_choice = "multi_choice"
    ranking = "ranking"
    text = "text"


class FollowupStatus(StrEnum):
    under_review = "under_review"  # در حال بررسی
    accepted = "accepted"          # پذیرفته‌شده
    pilot = "pilot"                # اجرای آزمایشی
    implemented = "implemented"    # اجراشده
    rejected = "rejected"          # ردشده با دلیل
    stopped = "stopped"            # متوقف‌شده با دلیل


# ── کیف پول و اعتبار خرید نسخهٔ ۱٫۱۰ ──

class WalletStatus(StrEnum):
    active = "active"
    frozen = "frozen"  # انجماد موقت — با دلیل و ممیزی؛ موجودی حفظ می‌شود


class WalletTxKind(StrEnum):
    topup = "topup"                    # شارژ کیف پول (تبدیل پول به اعتبار)
    purchase = "purchase"              # خرید از موجودی
    credit_purchase = "credit_purchase"  # خرید اعتباری (مصرف سقف اعتبار)
    repay = "repay"                    # بازپرداخت اعتبار از موجودی
    refund_in = "refund_in"            # بازگشت وجه به کیف پول
    charge = "charge"                  # پرداخت شارژ ماهانهٔ ساختمان (نسخهٔ ۱٫۱۱)
    admin_adjust = "admin_adjust"      # اصلاح دستی با دلیل و مجوز


class TopupStatus(StrEnum):
    pending = "pending"
    success = "success"
    failed = "failed"
    expired = "expired"


# ── شارژ ماهانهٔ ساختمان و مالی برج — نسخهٔ ۱٫۱۱ ──

class TariffMode(StrEnum):
    fixed = "fixed"      # مبلغ ثابت ماهانه برای باند متراژ
    per_m2 = "per_m2"    # مبلغ به‌ازای هر متر مربع


class AssessmentStatus(StrEnum):
    unpaid = "unpaid"        # پرداخت‌نشده
    partial = "partial"      # پرداخت جزئی
    paid = "paid"            # تسویه‌شده
    void = "void"            # ابطال‌شده (با دلیل)


class ChargeSource(StrEnum):
    auto = "auto"        # تولید خودکار طبق زمان‌بندی
    manual = "manual"    # صدور دستی مدیر/حسابدار


class ChargeMethod(StrEnum):
    wallet = "wallet"
    gateway = "gateway"
    cash = "cash"        # ثبت نقدی توسط حسابدار/مدیر


class FinanceKind(StrEnum):
    expense = "expense"  # هزینه
    income = "income"    # درآمد


class EntryStatus(StrEnum):
    active = "active"
    void = "void"        # ابطال با دلیل و ممیزی


# ── کنترل قابلیت‌ها در سطح برج (v1.16) ──

class FeatureStatus(StrEnum):
    active = "active"                  # فعال
    pilot_only = "pilot_only"          # فقط پایلوت
    new_ops_paused = "new_ops_paused"  # توقف عملیات جدید — تعهدات جاری مسیر مستقل دارند
    disabled = "disabled"              # غیرفعال


class RuleScope(StrEnum):
    market_default = "market_default"  # پیش‌فرض برج
    role = "role"                      # قاعده نقش
    category = "category"              # قاعده دستهٔ کالا
    role_category = "role_category"    # قاعده نقش‌و‌دسته — محدودکننده‌ترین سطح


class PolicyStatus(StrEnum):
    draft = "draft"
    published = "published"
    retired = "retired"


# ── داوری عرضه (v1.16) ──

class ReviewPath(StrEnum):
    simple = "simple"          # بررسی ساده — همان تأیید فعلی مدیر
    specialist = "specialist"  # داوری تخصصی
    economic = "economic"      # داوری اقتصادی و اجرایی
    halt = "halt"              # توقف/ارجاع تخصصی — عدم انتشار تا تعیین تکلیف


class PanelDecisionMode(StrEnum):
    panel_sufficient = "panel_sufficient"  # رأی معتبر هیئت برای پذیرش کافی است
    manager_final = "manager_final"        # پس از توصیهٔ مثبت، تأیید نهایی مدیر غیرذی‌نفع


class PanelMemberRole(StrEnum):
    coordinator = "coordinator"                    # هماهنگ‌کنندهٔ پرونده
    specialist = "specialist"                      # داور تخصصی
    economic = "economic"                          # داور اقتصادی
    executor = "executor"                          # داور اجرایی
    independent_reviewer = "independent_reviewer"  # بازبین مستقل


class PanelTermStatus(StrEnum):
    active = "active"
    ended = "ended"


class OfferCaseStatus(StrEnum):
    submitted = "submitted"
    assigned = "assigned"
    voting = "voting"
    decided = "decided"
    awaiting_manager = "awaiting_manager"  # توصیهٔ مثبت هیئت — منتظر تأیید نهایی مدیر
    returned = "returned"                  # برگشت برای اصلاح
    appealed = "appealed"
    finalized = "finalized"
    halted = "halted"
    cancelled = "cancelled"


class ReviewVoteChoice(StrEnum):
    accept = "accept"
    conditional = "conditional"
    revise = "revise"
    reject = "reject"


class ReviewOutcome(StrEnum):
    accepted = "accepted"
    conditional = "conditional"
    revise = "revise"
    rejected = "rejected"
    halted = "halted"


class AssignmentStatus(StrEnum):
    pending = "pending"
    completed = "completed"
    conflicted = "conflicted"
    reassigned = "reassigned"


class AppealStatus(StrEnum):
    open = "open"
    resolved = "resolved"


# ── شاهد قیمت بیرونی (v1.16) ──

class PriceSourceKind(StrEnum):
    manual_link = "manual_link"      # ثبت لینک و بررسی انسانی
    official_api = "official_api"    # خوراک رسمی طرف همکاری
    allowed_crawl = "allowed_crawl"  # واکشی محدود دامنهٔ مصوب


class PriceSourceStatus(StrEnum):
    active = "active"
    paused = "paused"
    broken = "broken"  # توقف واکشی تا بازبینی


class PriceSubmissionStatus(StrEnum):
    pending = "pending"
    verified = "verified"
    rejected = "rejected"


class MatchConfidence(StrEnum):
    exact = "exact"            # همان کالا
    comparable = "comparable"  # مشابه قابل‌مقایسه
    uncertain = "uncertain"    # نامطمئن/نامرتبط — فقط بررسی داخلی


class PriceFetchJobStatus(StrEnum):
    queued = "queued"
    running = "running"
    done = "done"
    failed = "failed"
    skipped = "skipped"  # مقصد نامجاز / منبع متوقف — بدون واکشی
