"""شاهد قیمت بیرونی — منبع، ثبت لینک، واکشی امن، مشاهدهٔ قیمت و تطبیق قابل بازبینی (v1.16).

قیمت خام با قیمت قابل مقایسه فرق دارد: مشاهدهٔ قیمت به معنی تغییر قیمت عرضه نیست؛
تطبیق «همان کالا / مشابه قابل‌مقایسه / نامطمئن» جدا از مشاهده ثبت می‌شود و رد یک
تطبیق، شاهد تاریخیِ استفاده‌شده در پروندهٔ قبلی را پاک نمی‌کند.
"""
from datetime import datetime

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime


class PriceSource(Base, TimestampMixin):
    """منبع قیمت — واکشی خودکار فقط برای دامنهٔ مصوب و منبع فعال؛ خرابی مکرر = توقف + هشدار."""
    __tablename__ = "price_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)   # PriceSourceKind
    base_domain: Mapped[str] = mapped_column(String(200), nullable=False)  # فهرست مجاز واکشی
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)  # PriceSourceStatus
    min_interval_seconds: Mapped[int] = mapped_column(Integer, default=3600, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text)
    robots_note: Mapped[str | None] = mapped_column(Text)  # شرایط استفاده / مجوز ثبت‌شده
    verified_by_id: Mapped[int | None] = mapped_column(Integer)


class PriceLinkSubmission(Base, TimestampMixin):
    """معرفی شاهد توسط فروشنده/مدیر — قیمت ادعایی تا بررسی «تأییدنشده» است؛
    سرور هر URL واردشده را خودکار باز نمی‌کند؛ لینک تأییدنشده فقط در صف بررسی می‌ماند."""
    __tablename__ = "price_link_submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    offer_id: Mapped[int | None] = mapped_column(ForeignKey("offers.id"), index=True)
    url: Mapped[str] = mapped_column(String(600), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    submitted_by_id: Mapped[int | None] = mapped_column(Integer)   # هویت ثبت‌کننده برای داور قابل مشاهده
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("price_sources.id"))
    verified_by_id: Mapped[int | None] = mapped_column(Integer)
    verify_note: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class PriceObservation(Base):
    """یک مشاهدهٔ قیمت — با تمام دادهٔ لازم برای قابل‌مقایسه بودن؛ ارقام و واحد یکسان‌سازی می‌شوند."""
    __tablename__ = "price_observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("price_sources.id"), index=True)
    submission_id: Mapped[int | None] = mapped_column(Integer)
    url: Mapped[str] = mapped_column(String(600), nullable=False)
    product_title: Mapped[str] = mapped_column(String(200), nullable=False)
    brand_model: Mapped[str | None] = mapped_column(String(150))
    external_id: Mapped[str | None] = mapped_column(String(100), index=True)  # شناسه/بارکد محصول در منبع
    size_value: Mapped[float | None] = mapped_column(Float)   # ۵ (بستهٔ ۵ کیلویی)
    size_unit: Mapped[str | None] = mapped_column(String(20))  # kg | l | count
    condition: Mapped[str] = mapped_column(String(10), default="new", nullable=False)  # new | used
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)            # مبلغ خام
    currency: Mapped[str | None] = mapped_column(String(10))                   # IRR | TOMAN | None=مبهم
    amount_toman: Mapped[int | None] = mapped_column(BigInteger)               # قیمت تبدیل‌شده
    discount_note: Mapped[str | None] = mapped_column(Text)
    shipping_known: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True, nullable=False)
    confidence: Mapped[str] = mapped_column(String(20), default="uncertain", nullable=False)
    match_basis: Mapped[str | None] = mapped_column(String(30))  # external_id | specs | title
    recorded_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class ProductPriceMatch(Base):
    """تأیید تطبیق مشاهده ↔ عرضه — مشاهده از تأیید تطبیق جدا است؛ رد تطبیق، شاهد تاریخی را پاک نمی‌کند."""
    __tablename__ = "product_price_matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True, nullable=False)
    observation_id: Mapped[int] = mapped_column(ForeignKey("price_observations.id"), index=True, nullable=False)
    confidence: Mapped[str] = mapped_column(String(20), nullable=False)  # exact | comparable | uncertain
    basis: Mapped[str | None] = mapped_column(String(30))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)  # رد تطبیق = غیرفعال
    verified_by_id: Mapped[int | None] = mapped_column(Integer)
    verified_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)


class PriceFetchJob(Base):
    """کار واکشی — در پردازشگر پس‌زمینهٔ جدا اجرا می‌شود؛ در پرتیبل با اجرای دستی مدیر."""
    __tablename__ = "price_fetch_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("price_sources.id"), index=True, nullable=False)
    submission_id: Mapped[int | None] = mapped_column(Integer)
    url: Mapped[str] = mapped_column(String(600), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="queued", nullable=False, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[str | None] = mapped_column(Text)
    observation_id: Mapped[int | None] = mapped_column(Integer)
    requested_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
