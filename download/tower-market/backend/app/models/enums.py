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
