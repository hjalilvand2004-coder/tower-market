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
