"""کیف پول و اعتبار خرید ساکنان — نسخهٔ ۱٫۱۰.

اصول طراحی:
- «شارژ کیف پول» همان تبدیل پول به اعتبار قابل‌خرید است؛ وجه ساکن در دفتر مالی
  از حساب بیرونی (درگاه) به «وجوه متعلق به خریداران» می‌رود — هرگز درآمد برج نیست.
- «خرید اعتباری» یعنی مصرف سقف اعتبار تعیین‌شدهٔ مدیریت برج؛ موجودی نقدی هرگز
  منفی نمی‌شود و خرید = موجودی نقدی + اعتبارِ در دسترس (حد قابل مصرف).
- هر تراکنش ماندهٔ پس از عملیات را ثبت می‌کند (قابلیت بازتولید و ممیزی).
- انجماد کیف پول موجودی را حفظ می‌کند؛ اصلاح دستی فقط با دلیل و ممیزی کامل.
- پرداخت سفارش با کیف پول، دقیقاً از همان مسیر استاندارد Payment/verify می‌گذرد
  تا همهٔ اثرات مالی (دفتر، رخداد حسابداری، اعلان‌ها) یکسان بماند.
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import TopupStatus, WalletStatus, WalletTxKind


class WalletAccount(Base, TimestampMixin):
    """کیف پول هر عضو در هر برج — موجودی نقدی + سقف اعتبار خرید + مصرف اعتبار."""
    __tablename__ = "wallet_accounts"
    __table_args__ = (UniqueConstraint("market_id", "user_id", name="uq_wallet_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    balance_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)      # موجودی نقدی (تأمین‌شده)
    credit_limit_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # سقف خرید اعتباری
    credit_used_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)   # اعتبار مصرف‌شده
    status: Mapped[str] = mapped_column(String(20), default=WalletStatus.active, nullable=False, index=True)
    status_note: Mapped[str | None] = mapped_column(String(300))
    created_by_id: Mapped[int | None] = mapped_column(Integer)


class WalletTopup(Base):
    """درخواست شارژ کیف پول — درگاه mock: تأیید idempotent مثل پرداخت سفارش."""
    __tablename__ = "wallet_topups"
    __table_args__ = (UniqueConstraint("provider", "provider_ref", name="uq_topup_provider_ref"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=TopupStatus.pending, nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(30), default="mock", nullable=False)
    provider_ref: Mapped[str | None] = mapped_column(String(120))
    paid_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    error_note: Mapped[str | None] = mapped_column(Text)
    callback_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class WalletTransaction(Base):
    """تراکنش کیف پول — همیشه با ماندهٔ پس از عملیات؛ خرید هر سفارش حداکثر یک‌بار."""
    __tablename__ = "wallet_transactions"
    __table_args__ = (
        UniqueConstraint("market_id", "wallet_id", "kind", "order_id", name="uq_wallet_tx_order"),
        Index("ix_wallet_tx_list", "market_id", "wallet_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallet_accounts.id"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # WalletTxKind
    direction: Mapped[str] = mapped_column(String(10), nullable=False)  # in / out
    amount_rials: Mapped[int] = mapped_column(BigInteger, nullable=False)
    balance_after: Mapped[int] = mapped_column(BigInteger, nullable=False)
    credit_used_after: Mapped[int] = mapped_column(BigInteger, nullable=False)
    order_id: Mapped[int | None] = mapped_column(Integer, index=True)
    topup_id: Mapped[int | None] = mapped_column(Integer, index=True)
    note: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
