"""ثبت همهٔ مدل‌ها در متادیتا — import این ماژول کافی است."""
from app.models.approval import ApprovalRequest
from app.models.audit import AuditLog
from app.models.cart import Cart, CartItem
from app.models.catalog import Offer, OfferVersion, Product, ProductReview, ProductVariant
from app.models.comms import Dispute, Notification
from app.models.delivery import Delivery
from app.models.enums import (  # noqa: F401 — دسترسی راحت
    ApprovalStatus, ApprovalType, CartStatus, DeliveryMethod, DeliveryStatus, DisputeStatus,
    IntegrationDirection, IntegrationEventStatus, MarketRole, MembershipStatus, OfferStatus,
    OrderStatus, PaymentStatus, ProductSource, RefundStatus, ReservationStatus,
    SellerOrderStatus, SellerProfileStatus, SettlementStatus, SupplyItemStatus, SupplySource,
)
from app.models.integration import ExternalMapping, IntegrationConfig, IntegrationEvent
from app.models.inventory import ExternalCatalogCache, InventoryBalance, InventoryReservation
from app.models.market import Category, Market, MarketRules, Membership, RoleAssignment, Unit
from app.models.order import Order, OrderItem, SellerOrder
from app.models.payment import IdempotencyKey, Payment, Refund, Settlement
from app.models.seller import SellerPermission, SellerProfile
from app.models.user import OtpRequest, RefreshTokenRecord, User

__all__ = [
    "ApprovalRequest", "AuditLog", "Cart", "CartItem", "Offer", "OfferVersion", "Product",
    "ProductReview", "ProductVariant", "Dispute", "Notification", "Delivery",
    "ExternalMapping", "IntegrationConfig", "IntegrationEvent",
    "ExternalCatalogCache", "InventoryBalance", "InventoryReservation",
    "Category", "Market", "MarketRules", "Membership", "RoleAssignment", "Unit",
    "Order", "OrderItem", "SellerOrder", "IdempotencyKey", "Payment", "Refund", "Settlement",
    "SellerPermission", "SellerProfile", "OtpRequest", "RefreshTokenRecord", "User",
]
