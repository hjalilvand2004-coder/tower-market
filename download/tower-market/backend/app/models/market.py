"""بازار (برج)، قوانین، واحدها، عضویت‌ها، نقش‌ها و دسته‌ها — مرجع اصلی دادهٔ «عضویت و مجوز فروش»."""
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import MembershipStatus, MarketRole


class Market(Base, TimestampMixin):
    __tablename__ = "markets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)  # کد دعوت/عضویت
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    address: Mapped[str | None] = mapped_column(String(300))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(Integer)

    rules: Mapped["MarketRules | None"] = relationship(back_populates="market", uselist=False)


class MarketRules(Base, TimestampMixin):
    """قوانین قابل تنظیم هر بازار (کارمزد، مهلت پرداخت، روش‌های تحویل، سیاست ویرایش عرضه، نظردهی)."""
    __tablename__ = "market_rules"

    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), primary_key=True)
    commission_percent: Mapped[int] = mapped_column(Integer, default=5, nullable=False)  # درصد کارمزد
    payment_deadline_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    allow_reviews: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_supply_chain: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    offer_edit_requires_reapproval: Mapped[bool] = mapped_column(
        default=False, nullable=False)  # تغییر قیمت/موجودی نیاز به تأیید مجدد؟
    delivery_methods: Mapped[list] = mapped_column(JSON, default=lambda: ["door", "lobby", "pickup"], nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="IRR", nullable=False)  # ریال
    updated_by_id: Mapped[int | None] = mapped_column(Integer)

    market: Mapped["Market"] = relationship(back_populates="rules")


class Unit(Base):
    __tablename__ = "units"
    __table_args__ = (UniqueConstraint("market_id", "unit_number", name="uq_market_unit"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    unit_number: Mapped[str] = mapped_column(String(30), nullable=False)  # شماره واحد
    block: Mapped[str | None] = mapped_column(String(50))
    area_m2: Mapped[int | None] = mapped_column(Integer)  # متراژ بر حسب متر مربع (پایهٔ محاسبهٔ شارژ)


class Membership(Base, TimestampMixin):
    __tablename__ = "memberships"
    __table_args__ = (UniqueConstraint("market_id", "user_id", name="uq_market_user_membership"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"))
    full_name: Mapped[str | None] = mapped_column(String(120))  # snapshot هنگام درخواست
    alias: Mapped[str | None] = mapped_column(String(60))       # اسم مستعار در خرید و فروش (v1.12)
    status: Mapped[str] = mapped_column(String(20), default=MembershipStatus.pending, nullable=False, index=True)
    requested_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    decided_by_id: Mapped[int | None] = mapped_column(Integer)
    note: Mapped[str | None] = mapped_column(Text)

    unit: Mapped["Unit | None"] = relationship("Unit")


class RoleAssignment(Base):
    """نقش‌ها انحصاری نیستند؛ یک کاربر می‌تواند هم‌زمان خریدار و فروشنده باشد."""
    __tablename__ = "role_assignments"
    __table_args__ = (UniqueConstraint("market_id", "user_id", "role", name="uq_market_user_role"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int | None] = mapped_column(ForeignKey("markets.id"), index=True)  # null فقط برای ابرمدیر
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(30), default=MarketRole.buyer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    granted_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class Category(Base, TimestampMixin):
    """دستهٔ محصولات در هر بازار؛ is_allowed=False یعنی ممنوع فروش."""
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("market_id", "name", name="uq_market_category_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    parent_id: Mapped[int | None] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    is_allowed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
