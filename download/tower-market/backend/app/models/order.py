"""سفارش مادر، زیرسفارش فروشنده و اقلام با snapshot قیمت و مشخصات.

- وضعیت پرداخت روی payment است، نه اینجا (تفکیک وضعیت‌ها — سند بند ۷).
- تغییر بعدی محصول/عرضه نباید سابقهٔ سفارش را تغییر دهد → همهٔ داده‌ها snapshot می‌شوند.
"""
from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import OrderStatus, SellerOrderStatus, SupplyItemStatus, SupplySource


class Order(Base, TimestampMixin):
    """سفارش مادر خریدار."""
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    order_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=OrderStatus.pending_payment, nullable=False, index=True)

    subtotal_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    delivery_total_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    node_fee_total_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # هزینهٔ خدمت گره — پرداخت‌کنندهٔ خریدار (v1.13)
    total_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="IRR", nullable=False)

    buyer_note: Mapped[str | None] = mapped_column(Text)
    paid_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    expired_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class SellerOrder(Base, TimestampMixin):
    """زیرسفارش مستقل متعلق به یک فروشنده — وضعیت مستقل از سایر زیرسفارش‌ها."""
    __tablename__ = "seller_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True, nullable=False)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    seller_profile_id: Mapped[int] = mapped_column(ForeignKey("seller_profiles.id"), index=True, nullable=False)
    sub_number: Mapped[str] = mapped_column(String(44), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=SellerOrderStatus.pending_accept,
                                        nullable=False, index=True)

    items_total_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    delivery_fee_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    total_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)

    delivery: Mapped[dict | None] = mapped_column(JSON)  # method/address/unit/contact/slot
    buyer_note: Mapped[str | None] = mapped_column(Text)

    accepted_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    ready_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    delivered_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    close_reason: Mapped[str | None] = mapped_column(Text)  # دلیل رد/لغو


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True, nullable=False)
    seller_order_id: Mapped[int] = mapped_column(ForeignKey("seller_orders.id"), index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True, nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    variant_id: Mapped[int | None] = mapped_column(Integer)

    # --- snapshot (قیمت و مشخصات لحظهٔ خرید) ---
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    variant_label: Mapped[str | None] = mapped_column(String(120))
    unit_label: Mapped[str | None] = mapped_column(String(30))
    image_url: Mapped[str | None] = mapped_column(String(400))
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    total_price_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)

    supply_source: Mapped[str] = mapped_column(String(20), default=SupplySource.seller_own, nullable=False)
    supply_status: Mapped[str] = mapped_column(String(20), default=SupplyItemStatus.auto_reserve, nullable=False)
    supply_external_ref: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)

    product: Mapped["Product"] = relationship("Product")
