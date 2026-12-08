"""اعتبار چندبعدی و ارزیابی عملکرد — نسخهٔ ۱٫۹.

اصول طراحی (سند نیازمندی‌ها):
- «اعتبار مشارکت و عملکرد در سامانه» جایگزین «امتیاز شهروندی کلی» است؛ خوش‌حسابی خرید،
  کیفیت فروشندگی و مشارکت در نظرسنجی سه موضوع متفاوت‌اند و ضعف در یکی نباید
  محدودیت نامرتبط در دیگری بسازد.
- امتیاز تجاری معیار ارزش اجتماعی یا «خوب بودن» همسایه نیست و هرگز بر حق سکونت،
  حق شرکت در نظرسنجی عمومی، اعتبار شکایت، وزن رأی یا دسترسی به اطلاعات خصوصی
  سایر ساکنان اثر نمی‌گذارد.
- امتیاز فقط از رویدادهای ضروری/قابل استنادِ سامانه محاسبه می‌شود؛ مسئولیت واقعی
  (تأمین‌کننده/نمایندهٔ تحویل) تفکیک می‌شود، تعداد نمونه و بازهٔ زمانی شفاف است،
  پروندهٔ باز تقصیر قطعی نیست و کم‌فعالیت «دادهٔ ناکافی» می‌گیرد نه رتبهٔ ضعیف.
- هر محاسبه نسخه‌دار است (policy_versions) و قابل بازتولید/اعتراض.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import AppealStatus, ReputationDimension, ScoreStatus


class ScoringPolicyVersion(Base):
    """نسخهٔ سیاست امتیازدهی به‌ازای هر بُعد — وزن‌ها پیشنهادی‌اند و پس از پایلوت تغییر می‌کنند."""
    __tablename__ = "scoring_policy_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int | None] = mapped_column(Integer, index=True)  # null = پیش‌فرض کل سامانه
    dimension: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    version_label: Mapped[str] = mapped_column(String(30), nullable=False)   # مثلاً 1.9.0
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    # وزن شاخص‌ها؛ برای فروشندگی نمونهٔ سند:
    # on_time_delivery ۳۰٪ / completeness ۲۵٪ / satisfaction ۲۰٪ / inventory_accuracy ۱۵٪ / response_timeliness ۱۰٪
    weights: Mapped[dict] = mapped_column(JSON, nullable=False)
    window_days: Mapped[int] = mapped_column(Integer, default=90, nullable=False)      # بازهٔ ارزیابی
    recency_half_life_days: Mapped[int] = mapped_column(Integer, default=45, nullable=False)  # وزن رویداد تازه‌تر بیشتر
    min_samples: Mapped[int] = mapped_column(Integer, default=5, nullable=False)       # کمتر = داده ناکافی
    min_order_rials: Mapped[int] = mapped_column(Integer, default=100_000, nullable=False)  # اثر خریدهای خرد محدود می‌شود
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class PerformanceEvent(Base):
    """رویداد عملکردی قابل استناد — فقط رویدادهای ضروریِ مرتبط با سامانه؛ ثبت ممیزی ≠ امتیازدهی.

    excluded=True یعنی رویداد برای ممیزی ثبت شده اما وارد مدل امتیاز نمی‌شود
    (مثلاً تأخیر تأمین‌کننده یا نمایندهٔ تحویل که مسئولیت فروشنده نیست).
    """
    __tablename__ = "performance_events"
    __table_args__ = (
        # جلوگیری از امتیاز مضاعف برای یک معامله: هر شاخص حداکثر یک رویداد به‌ازای هر سفارش
        UniqueConstraint("market_id", "user_id", "dimension", "metric_key", "order_id",
                         name="uq_perf_event_order_metric"),
        Index("ix_perf_user_dim_time", "market_id", "user_id", "dimension", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)  # موضوع ارزیابی
    counterparty_id: Mapped[int | None] = mapped_column(Integer, index=True)   # خریدار/طرف مقابل — برای تشخیص الگوی غیرعادی
    dimension: Mapped[str] = mapped_column(String(30), nullable=False)
    metric_key: Mapped[str] = mapped_column(String(40), nullable=False)  # on_time_delivery / completeness / satisfaction / ...
    value: Mapped[int] = mapped_column(Integer, nullable=False)          # ۰ تا ۱۰۰
    order_id: Mapped[int | None] = mapped_column(Integer, index=True)
    source: Mapped[str] = mapped_column(String(20), default="system", nullable=False)  # system / admin / seed
    excluded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    exclusion_reason: Mapped[str | None] = mapped_column(String(300))   # supplier_delay / agent_delay / minor_order / manual ...
    note: Mapped[str | None] = mapped_column(String(300))
    recorded_by_id: Mapped[int | None] = mapped_column(Integer)          # برای رویداد دستی مدیر (نیازمند مجوز و دلیل)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class ScoreSnapshot(Base, TimestampMixin):
    """عکس لحظه‌ای امتیاز یک بُعد — قابل بازتولید، با توضیح، تعداد نمونه و روند."""
    __tablename__ = "score_snapshots"
    __table_args__ = (
        Index("ix_score_latest", "market_id", "user_id", "dimension", "is_latest"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    dimension: Mapped[str] = mapped_column(String(30), nullable=False)
    policy_version_id: Mapped[int] = mapped_column(ForeignKey("scoring_policy_versions.id"), nullable=False)

    score: Mapped[int | None] = mapped_column(Integer)              # ۰..۱۰۰ — در داده ناکافی null
    status: Mapped[str] = mapped_column(String(20), default=ScoreStatus.insufficient_data, nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)     # کل رویدادها در بازه
    included_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)   # شمارندهٔ امتیاز
    excluded_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    window_start: Mapped[datetime | None] = mapped_column(UTCDateTime())
    window_end: Mapped[datetime | None] = mapped_column(UTCDateTime())
    trend_delta: Mapped[int | None] = mapped_column(Integer)        # تغییر نسبت به عکس قبلی
    factors: Mapped[dict | None] = mapped_column(JSON)              # تفکیک شاخص‌ها: [{metric, avg, weight, share}]
    exclusions: Mapped[dict | None] = mapped_column(JSON)           # [{reason, count}] — شفاف بودن استثناها
    badges: Mapped[dict | None] = mapped_column(JSON)               # نشان‌های معتبر این بُعد
    explanation: Mapped[str | None] = mapped_column(Text)           # توضیح قابل فهم برای کاربر
    is_latest: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class ScoreAppeal(Base):
    """اعتراض به امتیاز/داده — پذیرش اعتراض، رویداد را مستثنا و امتیاز را بازمحاسبه می‌کند."""
    __tablename__ = "score_appeals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    snapshot_id: Mapped[int | None] = mapped_column(Integer, index=True)
    event_id: Mapped[int | None] = mapped_column(Integer, index=True)   # اعتراض به رویداد مشخص یا کل عکس
    body: Mapped[str] = mapped_column(Text, nullable=False)             # اعتراض + مدارک
    status: Mapped[str] = mapped_column(String(20), default=AppealStatus.open, nullable=False, index=True)
    resolution_note: Mapped[str | None] = mapped_column(Text)
    excluded_event_ids: Mapped[dict | None] = mapped_column(JSON)       # رویدادهایی که با پذیرش مستثنا شدند
    reviewed_by_id: Mapped[int | None] = mapped_column(Integer)
    reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
