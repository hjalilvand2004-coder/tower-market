"""کنترل قابلیت‌ها در سطح برج — سیاست نسخه‌دار، قواعد عملیات‌محور، محدودیت سراسری و پایلوت (v1.16).

اصل طراحی: فعال بودن فروشندگی به‌معنی تأیید یک عرضه نیست؛ تنظیم قابلیت فقط می‌تواند
مجوز موجود را محدود کند، نه اینکه مجوز تازه بسازد. سیاست منتشرشده نسخه‌دار و
قابل بازسازی است؛ بازگشت به تنظیم قبلی با انتشار نسخهٔ جدید انجام می‌شود.
"""
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import FeatureStatus, PolicyStatus


class FeatureDefinition(Base, TimestampMixin):
    """تعریف قابلیت قابل تنظیم + فهرست عملیات آن — توسط ابرمدیر/seed نگه‌داری می‌شود."""
    __tablename__ = "feature_definitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)  # retail | store | ...
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    ops: Mapped[list] = mapped_column(JSON, default=list, nullable=False)  # [{"key","title"}]
    is_configurable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class FeatureGlobalConstraint(Base):
    """محدودیت سراسری ابرمدیر — بر تنظیم هر برج مقدم است (مسدودسازی فنی/امنیتی با دلیل)."""
    __tablename__ = "feature_global_constraints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    feature_key: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # disabled | new_ops_paused
    reason: Mapped[str] = mapped_column(Text, nullable=False)        # چه کسی، چرا — در ممیزی هم می‌ماند
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    released_by_id: Mapped[int | None] = mapped_column(Integer)
    release_note: Mapped[str | None] = mapped_column(Text)


class FeaturePolicyVersion(Base, TimestampMixin):
    """نسخهٔ سیاست قابلیت‌های یک برج — draft → published → retired (بدون پاک‌کردن سابقه)."""
    __tablename__ = "feature_policy_versions"
    __table_args__ = (UniqueConstraint("market_id", "version_no", name="uq_policy_version_no"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=PolicyStatus.draft, nullable=False, index=True)
    note: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    published_by_id: Mapped[int | None] = mapped_column(Integer)
    retired_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class FeatureRule(Base):
    """قاعدهٔ عملیات‌محور: وضعیت یک op برای نقش/دسته/پیش‌فرض برج در یک نسخهٔ سیاست.

    «صفحه» کنترل نمی‌شود؛ «عملیات» کنترل می‌شود تا پنهان‌کردن کارت در رابط،
    راه میان‌بر برای فراخوانی مستقیم API نباشد.
    """
    __tablename__ = "feature_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    policy_version_id: Mapped[int] = mapped_column(ForeignKey("feature_policy_versions.id"),
                                                   index=True, nullable=False)
    feature_key: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    op_key: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    scope: Mapped[str] = mapped_column(String(20), nullable=False)  # RuleScope
    role: Mapped[str | None] = mapped_column(String(30))            # MarketRole/MarketRoleExtended
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    status: Mapped[str] = mapped_column(String(20), default=FeatureStatus.active, nullable=False)
    starts_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    ends_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    note: Mapped[str | None] = mapped_column(Text)


class FeaturePilotEnrollment(Base, TimestampMixin):
    """ثبت پایلوت — قاعدهٔ pilot_only فقط در بازهٔ ثبت فعال است؛ انقضا = توقف عملیات جدید."""
    __tablename__ = "feature_pilot_enrollments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    feature_key: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    template_key: Mapped[str | None] = mapped_column(String(40))  # basic | pilot | full
    criteria_note: Mapped[str | None] = mapped_column(Text)       # معیارهای قابل مشاهده پایلوت
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    ends_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
