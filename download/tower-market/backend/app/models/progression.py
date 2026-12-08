"""مسیر رشد و ارتقای مرحله‌ای نقش‌ها — نسخهٔ ۱٫۹.

اصول طراحی:
- «امتیاز عملکرد» و «مجوز انجام فعالیت» دو مفهوم جدا هستند؛ امتیاز خوب کاربر را
  واجدِ بررسی می‌کند، اما مجوز بزرگ‌تر به آموزش، ظرفیت عملیاتی، قرارداد و
  تأیید رسیدگی‌کنندهٔ فاقد تعارض منافع هم نیاز دارد.
- توان‌های پرریسک (برداشت وجه، تأیید تسویه، داوری، مشاهدهٔ اطلاعات خصوصی،
  انتخاب تأمین‌کننده، تغییر قوانین) صرفاً با انتصاب رسمی (CapabilityGrant) فعال
  می‌شوند — هرگز با امتیاز.
- آستانه‌های ارتقا و تنزل متفاوت‌اند (hysteresis) تا کاربر مدام بین دو سطح نلرزد؛
  پیش از محدودیت عادی، اخطار و فرصت اصلاح داده می‌شود؛ لغو نقش یعنی حذف سوابق
  یا رهاکردن سفارش‌های جاری نیست.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import AppealStatus, CapabilityKey, PromotionStatus, SellerLevel


class RoleLevelPolicy(Base):
    """سیاست سطوح فروشندگی هر بازار — ظرفیت‌ها و شرایط ارتقا/تنزل نسخه‌دار."""
    __tablename__ = "role_level_policies"
    __table_args__ = (UniqueConstraint("market_id", "level", name="uq_level_policy"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    level: Mapped[str] = mapped_column(String(30), nullable=False)       # SellerLevel
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)    # ترتیب صعودی سطح
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    badge_label: Mapped[str] = mapped_column(String(60), nullable=False)  # نشان عمومی فروشگاه
    capacity: Mapped[dict] = mapped_column(JSON, nullable=False)          # {max_active_offers, max_open_orders, ...}
    # شرایط ارتقا از سطح قبل: {min_delivered_orders, min_sales_score, training_courses, clean_record}
    promotion_criteria: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    # آستانه‌های تنزل با hysteresis: {warn_below, warn_grace_days, demote_below, min_samples}
    demotion: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class PromotionApplication(Base, TimestampMixin):
    """درخواست ارتقا/تنزل سطح — امتیاز خوب فقط «واجد بررسی» می‌سازد؛ تصمیم مستند است."""
    __tablename__ = "promotion_applications"
    __table_args__ = (
        Index("ix_promo_user", "market_id", "user_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    current_level: Mapped[str] = mapped_column(String(30), nullable=False)
    target_level: Mapped[str] = mapped_column(String(30), nullable=False)
    is_demotion: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=PromotionStatus.submitted, nullable=False, index=True)
    criteria_check: Mapped[dict | None] = mapped_column(JSON)   # عکس نتیجهٔ بررسی شروط هنگام ثبت
    motivation_note: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    decided_by_id: Mapped[int | None] = mapped_column(Integer)
    decision_note: Mapped[str | None] = mapped_column(Text)


class PromotionReview(Base):
    """بررسی درخواست ارتقا — رسیدگی‌کننده باید فاقد تعارض منافع باشد و اظهار کند."""
    __tablename__ = "promotion_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("promotion_applications.id"), index=True, nullable=False)
    reviewer_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    declared_conflict: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    conflict_note: Mapped[str | None] = mapped_column(Text)
    decision: Mapped[str] = mapped_column(String(20), nullable=False)   # approve / reject
    checks: Mapped[dict | None] = mapped_column(JSON)                    # عکس شروط در لحظهٔ تصمیم
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class CapabilityGrant(Base):
    """انتصاب رسمیِ توان پرریسک — مستقل از امتیاز؛ با دلیل، مجوز اعطاکننده و انقضا."""
    __tablename__ = "capability_grants"
    __table_args__ = (Index("ix_cap_user", "market_id", "user_id", "capability", "is_active"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    capability: Mapped[str] = mapped_column(String(40), nullable=False)  # CapabilityKey
    appointment_ref: Mapped[str] = mapped_column(String(200), nullable=False)  # مرجع انتصاب رسمی/مصوبه
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    granted_by_id: Mapped[int] = mapped_column(Integer, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    revoked_by_id: Mapped[int | None] = mapped_column(Integer)
    revoke_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class TrainingCompletion(Base):
    """تکمیل آموزش — شرط آمادگی است، جایگزین عملکرد واقعی نمی‌شود."""
    __tablename__ = "training_completions"
    __table_args__ = (UniqueConstraint("market_id", "user_id", "course_key", name="uq_training_course"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    course_key: Mapped[str] = mapped_column(String(40), nullable=False)
    # self_reported (اعلام فرد) → verified (تأیید مسئول) — ارتقا فقط با verified شمرده می‌شود
    status: Mapped[str] = mapped_column(String(20), default="self_reported", nullable=False)
    certificate_ref: Mapped[str | None] = mapped_column(String(200))
    completed_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    verified_by_id: Mapped[int | None] = mapped_column(Integer)
    verified_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class QualificationRecord(Base):
    """مدارک و تجربهٔ مرتبط — ورود به فعالیت‌های نیازمند صلاحیت."""
    __tablename__ = "qualification_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)   # document / certificate / experience
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="submitted", nullable=False)  # submitted/verified/rejected
    note: Mapped[str | None] = mapped_column(Text)
    verified_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
