"""کاتالوگ: محصول، گونه، عرضهٔ فروشنده، نسخهٔ تأییدشده و نظر خریداران.

اصل کلیدی سند: «محصول» و «عرضهٔ فروشنده» جدا هستند — دو ساکن می‌توانند یک محصول
را با قیمت، موجودی و شرایط تحویل متفاوت عرضه کنند.
"""
from datetime import datetime

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import OfferStatus, ProductSource


class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    brand: Mapped[str | None] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(Text)
    unit_label: Mapped[str | None] = mapped_column(String(30))  # کیلوگرم / عدد / بسته
    images: Mapped[list | None] = mapped_column(JSON)
    specs: Mapped[dict | None] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(20), default=ProductSource.local, nullable=False)
    external_product_id: Mapped[str | None] = mapped_column(String(100), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(Integer)


class ProductVariant(Base):
    """گونهٔ محصول (وزن/اندازه/بسته‌بندی)."""
    __tablename__ = "product_variants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True, nullable=False)
    sku: Mapped[str | None] = mapped_column(String(60))
    attributes: Mapped[dict | None] = mapped_column(JSON)  # {"وزن": "۵ کیلوگرم"}
    label: Mapped[str | None] = mapped_column(String(120))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Offer(Base, TimestampMixin):
    """عرضهٔ فروشنده — قیمت، موجودی، شرایط تحویل و منبع تأمین اینجا است."""
    __tablename__ = "offers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    seller_profile_id: Mapped[int] = mapped_column(ForeignKey("seller_profiles.id"), index=True, nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True, nullable=False)
    variant_id: Mapped[int | None] = mapped_column(ForeignKey("product_variants.id"))

    status: Mapped[str] = mapped_column(String(20), default=OfferStatus.draft, nullable=False, index=True)

    price_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)             # ریال
    compare_at_price_rials: Mapped[int | None] = mapped_column(BigInteger)           # قیمت قبل از تخفیف
    min_order_qty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_order_qty: Mapped[int | None] = mapped_column(Integer)
    supply_source: Mapped[str] = mapped_column(String(20), nullable=False)  # seller_own | supply_chain
    prep_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)     # زمان آماده‌سازی
    delivery_methods: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    delivery_fee_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    free_delivery_over_rials: Mapped[int | None] = mapped_column(BigInteger)
    # مقدار عددی در واحد_label برای «مقایسهٔ واقعی قیمت» (v1.15) — مثلاً بستهٔ ۵کیلویی: unit_qty=5
    unit_qty: Mapped[float | None] = mapped_column(Float)
    storage_conditions: Mapped[str | None] = mapped_column(Text)
    expiry_note: Mapped[str | None] = mapped_column(Text)                            # تاریخ انقضا/حساسیت
    note: Mapped[str | None] = mapped_column(Text)

    pending_changes: Mapped[dict | None] = mapped_column(JSON)  # تغییر در حال بررسی — بدون تأیید اعمال نمی‌شود
    active_version_id: Mapped[int | None] = mapped_column(Integer)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    product: Mapped["Product"] = relationship("Product")
    variant: Mapped["ProductVariant | None"] = relationship("ProductVariant")


class OfferVersion(Base):
    """نسخهٔ تأییدشدهٔ عرضه + تاریخچهٔ تغییرات (snapshot)."""
    __tablename__ = "offer_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True, nullable=False)
    version_no: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)  # snapshot کامل فیلدهای فروش
    approved_by_id: Mapped[int | None] = mapped_column(Integer)
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ProductReview(Base):
    __tablename__ = "product_reviews"
    __table_args__ = (UniqueConstraint("seller_order_id", name="uq_review_per_suborder"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    seller_order_id: Mapped[int] = mapped_column(Integer, nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True, nullable=False)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)  # 1..5
    text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
