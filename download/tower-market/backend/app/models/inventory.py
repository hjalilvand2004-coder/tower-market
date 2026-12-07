"""موجودی شخصی فروشنده، رزروها و کش کاتالوگ زنجیرهٔ تأمین.

کنترل هم‌زمانی: رزرو با UPDATE شرطی اتمیک انجام می‌شود
(`UPDATE ... WHERE available >= qty`) تا خرید هم‌زمان هرگز موجب فروش
بیش از موجودی نشود (معیار پذیرش سند).
"""
from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import ReservationStatus


class InventoryBalance(Base, TimestampMixin):
    """موجودی شخصی فروشنده برای هر عرضه (فقط برای supply_source=seller_own)."""
    __tablename__ = "inventory_balances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), unique=True, index=True, nullable=False)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    on_hand: Mapped[int] = mapped_column(Integer, default=0, nullable=False)   # موجودی فیزیکی
    reserved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # رزروشده (هنوز تحویل نشده)

    @property
    def available(self) -> int:
        return self.on_hand - self.reserved


class InventoryReservation(Base):
    __tablename__ = "inventory_reservations"
    __table_args__ = (UniqueConstraint("order_item_id", name="uq_reservation_per_item"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True, nullable=False)
    order_item_id: Mapped[int] = mapped_column(Integer, nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=ReservationStatus.reserved, nullable=False, index=True)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    released_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class ExternalCatalogCache(Base, TimestampMixin):
    """کش کاتالوگ/موجودی سامانهٔ زنجیرهٔ تأمین — مرجع اصلی موجودیِ تأمین‌کننده بیرون از بازار است."""
    __tablename__ = "external_catalog_cache"
    __table_args__ = (UniqueConstraint("provider", "external_product_id", name="uq_provider_external_product"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    external_product_id: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category_name: Mapped[str | None] = mapped_column(String(80))
    unit_label: Mapped[str | None] = mapped_column(String(30))
    base_price_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    available_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lead_time_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON)
    fetched_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
