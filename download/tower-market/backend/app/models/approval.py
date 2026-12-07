"""درخواست‌های تأیید — تأیید صلاحیت فروشنده، تأیید عرضه و تأیید تغییرات."""
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import ApprovalStatus


class ApprovalRequest(Base, TimestampMixin):
    __tablename__ = "approval_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)  # seller_application | offer | offer_change
    seller_profile_id: Mapped[int | None] = mapped_column(ForeignKey("seller_profiles.id"), index=True)
    offer_id: Mapped[int | None] = mapped_column(ForeignKey("offers.id"), index=True)
    payload: Mapped[dict | None] = mapped_column(JSON)   # محتوای درخواست برای نمایش به مدیر
    status: Mapped[str] = mapped_column(String(20), default=ApprovalStatus.pending, nullable=False, index=True)
    requested_by_id: Mapped[int] = mapped_column(Integer, nullable=False)
    decided_by_id: Mapped[int | None] = mapped_column(Integer)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    note: Mapped[str | None] = mapped_column(Text)
