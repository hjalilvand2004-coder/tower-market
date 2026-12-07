"""پرداخت، بازپرداخت، تسویه و کلیدهای Idempotency.

- وضعیت پرداخت خریدار جدا از وضعیت تسویهٔ فروشنده است.
- callback تکراری به‌واسطهٔ قفل وضعیت + کلید idempotency هیچ رکورد تکراری نمی‌سازد.
"""
from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import PaymentStatus, RefundStatus, SettlementStatus


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"
    __table_args__ = (UniqueConstraint("provider", "provider_ref", name="uq_payment_provider_ref"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(30), default="mock", nullable=False)
    provider_ref: Mapped[str | None] = mapped_column(String(120))  # authority/شماره پیگیری درگاه
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default=PaymentStatus.pending, nullable=False, index=True)
    paid_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    error_note: Mapped[str | None] = mapped_column(Text)
    callback_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # شمارش callbackهای تکراری


class Refund(Base, TimestampMixin):
    __tablename__ = "refunds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    payment_id: Mapped[int] = mapped_column(ForeignKey("payments.id"), index=True, nullable=False)
    seller_order_id: Mapped[int | None] = mapped_column(Integer, index=True)  # null = بازپرداخت کل سفارش
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default=RefundStatus.pending, nullable=False)
    provider_ref: Mapped[str | None] = mapped_column(String(120))
    processed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    created_by_id: Mapped[int | None] = mapped_column(Integer)


class Settlement(Base, TimestampMixin):
    """وضعیت تسویه با فروشنده — مستقل از وضعیت پرداخت خریدار."""
    __tablename__ = "settlements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seller_order_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    seller_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    gross_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    commission_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    net_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=SettlementStatus.pending, nullable=False, index=True)
    period_label: Mapped[str | None] = mapped_column(String(30))  # مثلاً 1405-01
    settled_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    settled_by_id: Mapped[int | None] = mapped_column(Integer)


class IdempotencyKey(Base):
    """برای عملیات تکرارپذیر (checkout، verify پرداخت): پاسخ اول ذخیره و در تکرار بازگردانده می‌شود."""
    __tablename__ = "idempotency_keys"
    __table_args__ = (UniqueConstraint("key", "user_id", "endpoint", name="uq_idempotency"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(80), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    endpoint: Mapped[str] = mapped_column(String(150), nullable=False)
    response_status: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
