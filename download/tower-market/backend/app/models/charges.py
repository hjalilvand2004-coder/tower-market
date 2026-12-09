"""شارژ ماهانهٔ ساختمان و مالی برج — نسخهٔ ۱٫۱۱.

اصول:
- تعرفه به تفکیک باند متراژ (مبلغ ثابت ماهانه یا مبلغ به‌ازای هر متر مربع).
- زمان‌بندی تولید خودکار (مثلاً روز اول هر ماه) — ایدمپوتنت به‌ازای هر دوره.
- قبض شارژ به‌ازای هر واحد در هر دوره؛ پرداخت کامل/جزئی از کیف پول، درگاه یا ثبت نقدی توسط حسابدار.
- سرفصل‌های هزینه‌ای/درآمدی توسط مدیر برج یا حسابدار تعریف می‌شود؛ ثبت هزینه/درآمد با سند و ممیزی.
- بدهکاری واحد = مجموع قبض‌های پرداخت‌نشده؛ بستانکاری = اضافه‌پرداخت.
"""
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import (AssessmentStatus, ChargeMethod, ChargeSource, EntryStatus,
                              FinanceKind, TariffMode)


class ChargeTariff(Base, TimestampMixin):
    """تعرفهٔ شارژ — باند متراژ: تا max و از min متر مربع؛ مبلغ ثابت یا هر متر."""
    __tablename__ = "charge_tariffs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)          # مثلاً «واحد تا ۸۰ متر»
    mode: Mapped[str] = mapped_column(String(10), default=TariffMode.fixed, nullable=False)
    min_area_m2: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_area_m2: Mapped[int | None] = mapped_column(Integer)                 # null = بدون سقف
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)    # fixed: ماهانه / per_m2: هر متر
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class ChargeSchedule(Base, TimestampMixin):
    """زمان‌بندی تولید خودکار شارژ ماهانه — به‌ازای هر برج."""
    __tablename__ = "charge_schedules"
    __table_args__ = (UniqueConstraint("market_id", name="uq_charge_schedule_market"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    day_of_month: Mapped[int] = mapped_column(Integer, default=1, nullable=False)   # روز تولید (۱ = اول هر ماه)
    due_days: Mapped[int] = mapped_column(Integer, default=10, nullable=False)      # مهلت پرداخت (روز بعد از تولید)
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    last_period: Mapped[str | None] = mapped_column(String(10))                     # آخرین دورهٔ تولیدشده
    updated_by_id: Mapped[int | None] = mapped_column(Integer)


class ChargeAssessment(Base, TimestampMixin):
    """قبض شارژ ماهانهٔ یک واحد برای یک دوره — ایدمپوتنت (واحد×دوره یکتا)."""
    __tablename__ = "charge_assessments"
    __table_args__ = (UniqueConstraint("market_id", "unit_id", "period_label", name="uq_assessment_period"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), index=True, nullable=False)
    period_label: Mapped[str] = mapped_column(String(10), nullable=False)     # 1405-01
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    paid_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=AssessmentStatus.unpaid, nullable=False, index=True)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(10), default=ChargeSource.auto, nullable=False)
    area_m2_snapshot: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # متراژ هنگام صدور
    tariff_title_snapshot: Mapped[str | None] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    voided_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    void_reason: Mapped[str | None] = mapped_column(Text)


class ChargePayment(Base, TimestampMixin):
    """پرداخت شارژ — کیف پول / درگاه / ثبت نقدی توسط حسابدار."""
    __tablename__ = "charge_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("charge_assessments.id"), index=True, nullable=False)
    unit_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    payer_user_id: Mapped[int | None] = mapped_column(Integer)                # null = پرداخت نقدی بدون کاربر
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    method: Mapped[str] = mapped_column(String(20), default=ChargeMethod.wallet, nullable=False)
    ref: Mapped[str | None] = mapped_column(String(120))                      # شمارهٔ پیگیری / شناسهٔ تراکنش کیف پول
    wallet_tx_id: Mapped[int | None] = mapped_column(Integer)
    paid_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    note: Mapped[str | None] = mapped_column(Text)


class FinanceAccount(Base, TimestampMixin):
    """سرفصل هزینه‌ای/درآمدی — توسط مدیر برج یا حسابدار تعریف می‌شود."""
    __tablename__ = "finance_accounts"
    __table_args__ = (UniqueConstraint("market_id", "kind", "name", name="uq_finance_account"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)  # expense / income
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class FinanceEntry(Base, TimestampMixin):
    """ثبت هزینه/درآمد برج تحت یک سرفصل — با سند تاریخ و روش پرداخت."""
    __tablename__ = "finance_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    account_id: Mapped[int] = mapped_column(ForeignKey("finance_accounts.id"), index=True, nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)        # expense / income (از سرفصل)
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)           # شرح سند
    occurred_at: Mapped[date] = mapped_column(Date, nullable=False)
    method: Mapped[str] = mapped_column(String(20), default="cash", nullable=False)  # cash/bank/other
    receipt_no: Mapped[str | None] = mapped_column(String(60))
    period_label: Mapped[str | None] = mapped_column(String(10))              # دورهٔ جلالی برای گزارش روند
    status: Mapped[str] = mapped_column(String(10), default=EntryStatus.active, nullable=False, index=True)
    void_reason: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
