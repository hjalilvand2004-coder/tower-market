"""پروفایل فروشندگی و مجوز دسته‌های مجاز — تأیید فروشنده ≠ اجازهٔ فروش هر کالا."""
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import SellerProfileStatus


class SellerProfile(Base, TimestampMixin):
    __tablename__ = "seller_profiles"
    __table_args__ = (UniqueConstraint("market_id", "user_id", name="uq_market_seller_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)   # نام نمایشی فروشگاه
    description: Mapped[str | None] = mapped_column(Text)                    # توضیح فعالیت
    proposed_categories: Mapped[list | None] = mapped_column(JSON)           # دسته‌های پیشنهادی
    supply_methods: Mapped[list | None] = mapped_column(JSON)                # روش‌های تأمین
    delivery_methods: Mapped[list | None] = mapped_column(JSON)              # روش‌های تحویل
    working_hours: Mapped[dict | None] = mapped_column(JSON)                 # ساعات فعالیت
    settlement_info: Mapped[dict | None] = mapped_column(JSON)               # اطلاعات تسویه (محافظت‌شده)
    status: Mapped[str] = mapped_column(String(20), default=SellerProfileStatus.draft,
                                       nullable=False, index=True)
    submitted_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    decided_by_id: Mapped[int | None] = mapped_column(Integer)
    note: Mapped[str | None] = mapped_column(Text)


class SellerPermission(Base):
    """مجوز فروش دستهٔ مشخص به فروشندهٔ مشخص در بازار مشخص."""
    __tablename__ = "seller_permissions"
    __table_args__ = (UniqueConstraint("seller_profile_id", "category_id", name="uq_seller_category"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seller_profile_id: Mapped[int] = mapped_column(ForeignKey("seller_profiles.id"), index=True, nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True, nullable=False)
    allowed_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
