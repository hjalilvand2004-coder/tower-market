"""یکپارچه‌سازی با سامانه‌های زنجیرهٔ تأمین: نگاشت شناسه‌ها، صف رخدادها (Outbox) و webhookها.

- external_mappings: نگهداری هم‌زمان شناسهٔ داخلی و شناسهٔ سامانهٔ خارجی.
- integration_events: صف ارسال با retry کنترل‌شده؛ موارد ناامید به status=dead می‌روند (DLQ).
"""
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import IntegrationDirection


class ExternalMapping(Base, TimestampMixin):
    __tablename__ = "external_mappings"
    __table_args__ = (
        UniqueConstraint("provider", "entity_type", "internal_id", name="uq_map_internal"),
        UniqueConstraint("provider", "entity_type", "external_id", name="uq_map_external"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)  # product | order | reservation | ...
    internal_id: Mapped[int] = mapped_column(Integer, nullable=False)
    external_id: Mapped[str] = mapped_column(String(120), nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON)


class IntegrationEvent(Base):
    __tablename__ = "integration_events"
    __table_args__ = (
        UniqueConstraint("provider", "external_event_id", name="uq_webhook_dedupe"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    direction: Mapped[str] = mapped_column(String(10), default=IntegrationDirection.outbound, nullable=False)
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    external_event_id: Mapped[str | None] = mapped_column(String(120))  # dedupe webhookهای تکراری
    ref_id: Mapped[int | None] = mapped_column(Integer)                 # شناسهٔ رکورد مرتبط داخلی
    payload: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    next_retry_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    last_error: Mapped[str | None] = mapped_column(Text)
    processed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class IntegrationConfig(Base, TimestampMixin):
    """پیکربندی اتصال هر تأمین‌کننده (توسط ابرمدیر) — کلیدها فقط mask نمایش داده می‌شوند."""
    __tablename__ = "integration_configs"
    __table_args__ = (UniqueConstraint("provider", name="uq_provider_config"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(300))
    api_key_masked: Mapped[str | None] = mapped_column(String(40))
    api_key_secret: Mapped[str | None] = mapped_column(Text)  # رمزنگاری در تولید
    webhook_secret: Mapped[str | None] = mapped_column(String(120))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
