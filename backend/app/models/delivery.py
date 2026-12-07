"""تحویل هر زیرسفارش — روش‌ها: درب واحد، لابی، دریافت از فروشنده، نماینده.

کد تحویل فقط برای انجام تحویل نمایش داده می‌شود؛ شماره واحد و تماس نیز در
پنل فروشنده فقط پس از پرداخت و پذیرش سفارش نمایش داده می‌شود.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import DeliveryStatus


class Delivery(Base, TimestampMixin):
    __tablename__ = "deliveries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seller_order_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    method: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=DeliveryStatus.pending, nullable=False, index=True)

    address_text: Mapped[str | None] = mapped_column(String(300))
    unit_number: Mapped[str | None] = mapped_column(String(30))
    contact_name: Mapped[str | None] = mapped_column(String(120))
    contact_phone: Mapped[str | None] = mapped_column(String(20))
    slot: Mapped[str | None] = mapped_column(String(80))  # بازهٔ تحویل انتخابی خریدار

    delivery_code: Mapped[str | None] = mapped_column(String(10))  # کد تحویل (فقط پس از ready معنا دارد)
    assigned_agent_id: Mapped[int | None] = mapped_column(Integer)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    picked_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    delivered_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    failed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    fail_reason: Mapped[str | None] = mapped_column(Text)
