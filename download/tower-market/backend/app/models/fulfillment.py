"""گره انجام سفارش (فروشگاه فیزیکی برج) — نسخهٔ ۱٫۱۳.

اصل سند نیازمندی‌ها:
- گره یک «مکان عملیاتی اختیاری» است؛ استفاده از آن هرگز شرط فروشندگی یا خرید نیست.
- هر معامله مستقل تعیین می‌کند گره چه نقشی دارد (نقطه تحویل، نگهدارنده، عامل فروش، توزیع رفاه).
- فروشنده با «توافق نسخه‌دار» رضایت خود را برای شرایط مشخص ثبت می‌کند؛ برای سفارش‌های
  بازِ پیش از توقف، نسخهٔ قبلی تا تحویل/مرجوعی/تسویه معتبر می‌ماند.
- اقلام یک زیرسفارش می‌توانند مسیرهای اجرای متفاوت داشته باشند → گروه انجام سفارش.
- گروه‌ها مستقل‌اند: لغو یا تأخیر یک گروه بقیه را نمی‌شکند و کد تحویل به گروه تعلق دارد.
- نگهداری کالا مالکیت را تغییر نمی‌دهد: مالک و فروشندهٔ معامله همان فروشنده است و
  جابه‌جایی با movement ثبت می‌شود؛ مقصد پیش از تأیید دریافت، قابل‌فروش نمی‌شود.
"""
from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import (AgreementStatus, CustodyEventType, GroupStatus, MovementStatus,
                              MovementType)


class FulfillmentNode(Base, TimestampMixin):
    """گره عملیاتی (فروشگاه برج) — محل، ظرفیت و وضعیت فعالیت."""
    __tablename__ = "fulfillment_nodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    location_text: Mapped[str | None] = mapped_column(String(200))      # مثلاً «لابی، طبقهٔ همکف»
    open_hours: Mapped[dict | None] = mapped_column(JSON)               # ساعات فعالیت
    max_daily_parcels: Mapped[int | None] = mapped_column(Integer)      # ظرفیت روزانهٔ تحویل
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False, index=True)
    note: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[int | None] = mapped_column(Integer)


class NodeOperator(Base):
    """اپراتور گره با حساب شخصی — هیچ حساب مشترکی مجاز نیست؛ فقط عملیات گرهٔ خودش."""
    __tablename__ = "node_operators"
    __table_args__ = (UniqueConstraint("node_id", "user_id", name="uq_node_operator"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("fulfillment_nodes.id"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    granted_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class NodeCapability(Base):
    """خدمات مجاز گره به تفکیک دستهٔ کالا — بدون این رکورد، گره برای آن خدمت/دسته قابل انتخاب نیست."""
    __tablename__ = "node_capabilities"
    __table_args__ = (UniqueConstraint("node_id", "service", "category_id",
                                       name="uq_node_service_category"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("fulfillment_nodes.id"), index=True, nullable=False)
    service: Mapped[str] = mapped_column(String(30), nullable=False, index=True)  # NodeService
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), index=True)  # null = همهٔ دسته‌ها
    allowed: Mapped[bool] = mapped_column(default=True, nullable=False)
    capacity_limit: Mapped[int | None] = mapped_column(Integer)          # سقف هم‌زمان این خدمت
    # تعرفهٔ انتشار عمومی — نرخ نهایی از توافق نسخهٔ پذیرفته‌شدهٔ فروشنده می‌آید (snapshot در گروه)
    fee_payer: Mapped[str] = mapped_column(String(10), default="seller", nullable=False)  # seller | buyer
    fee_mode: Mapped[str] = mapped_column(String(10), default="fixed", nullable=False)    # fixed | percent
    fee_amount_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    fee_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fee_cap_rials: Mapped[int | None] = mapped_column(BigInteger)        # سقف مبلغ خدمت
    notes: Mapped[str | None] = mapped_column(Text)


class SellerNodeAgreementVersion(Base, TimestampMixin):
    """توافق نسخه‌دار فروشنده با گره — نرخ، مسئولیت و شرایط خروج؛ تغییر نرخ = نسخهٔ تازه.

    نسخهٔ قبلی برای سفارش‌ها و موجودی‌های باز تا تحویل/مرجوعی/تسویه معتبر می‌ماند.
    """
    __tablename__ = "seller_node_agreement_versions"
    __table_args__ = (UniqueConstraint("seller_profile_id", "node_id", "version_no",
                                       name="uq_agreement_version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    seller_profile_id: Mapped[int] = mapped_column(ForeignKey("seller_profiles.id"), index=True, nullable=False)
    node_id: Mapped[int] = mapped_column(ForeignKey("fulfillment_nodes.id"), index=True, nullable=False)
    version_no: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=AgreementStatus.active,
                                        nullable=False, index=True)
    # {"services": {"delivery_point": {"fee_payer": "seller", "fee_mode": "percent",
    #    "fee_percent": 3, "fee_cap_rials": 500000, "custody_days": 7}}, ...}
    terms: Mapped[dict] = mapped_column(JSON, nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    accepted_by_id: Mapped[int | None] = mapped_column(Integer)          # فروشندهٔ پذیرنده
    terminated_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    terminate_reason: Mapped[str | None] = mapped_column(Text)
    terminate_by_id: Mapped[int | None] = mapped_column(Integer)
    created_by_id: Mapped[int | None] = mapped_column(Integer)


class NodePickupWindow(Base):
    """بازهٔ دریافت در گره — وعدهٔ تحویل بر پایهٔ ظرفیت واقعی، نه صرفاً فعال بودن گره (v1.15).

    بازه‌ها عینی و تاریخ‌دارند (مثلاً امروز ۱۸–۲۰ با ظرفیت ۱۲)؛ هر رزرو یک جایگاه از ظرفیت را
    می‌گیرد و با لغو/شکست گروه آزاد می‌شود.
    """
    __tablename__ = "node_pickup_windows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("fulfillment_nodes.id"), index=True, nullable=False)
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True, nullable=False)
    ends_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    note: Mapped[str | None] = mapped_column(String(200))
    created_by_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class NodeWindowReservation(Base):
    """رزرو جایگاه بازهٔ دریافت — یک گروه حداکثر یک بازه؛ آزادسازی در لغو/شکست گروه."""
    __tablename__ = "node_window_reservations"
    __table_args__ = (UniqueConstraint("window_id", "group_id", name="uq_window_group"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    window_id: Mapped[int] = mapped_column(ForeignKey("node_pickup_windows.id"), index=True, nullable=False)
    group_id: Mapped[int] = mapped_column(ForeignKey("fulfillment_groups.id"),
                                          unique=True, index=True, nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class FulfillmentGroup(Base, TimestampMixin):
    """گروه انجام سفارش — یک مسیر اجرا برای بخشی از اقلام زیرسفارش؛ وضعیت و هزینهٔ مستقل.

    service=delivery_point یعنی تحویل از گره؛ service=direct یعنی مسیر مستقیم فروشنده
    (فقط وقتی زیرسفارش چندمسیره است ساخته می‌شود؛ زیرسفارش تک‌مسیرهٔ مستقیم بدون گروه است
    تا جریان قدیم دست‌نخورده بماند).
    """
    __tablename__ = "fulfillment_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seller_order_id: Mapped[int] = mapped_column(ForeignKey("seller_orders.id"), index=True, nullable=False)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    node_id: Mapped[int | None] = mapped_column(ForeignKey("fulfillment_nodes.id"), index=True)
    service: Mapped[str] = mapped_column(String(30), nullable=False)     # NodeService | direct
    seq: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=GroupStatus.pending,
                                        nullable=False, index=True)

    # هزینهٔ خدمت گره — نرخ در لحظهٔ ثبت معامله ثابت می‌شود (snapshot)
    fee_rials: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    fee_payer: Mapped[str | None] = mapped_column(String(10))            # seller | buyer | None(مستقیم)
    fee_breakdown: Mapped[dict | None] = mapped_column(JSON)             # مبنای محاسبه برای شفافیت/حسابرسی
    fee_entry_id: Mapped[int | None] = mapped_column(Integer)            # سند دفتر — برای سند معکوس

    pickup_code: Mapped[str | None] = mapped_column(String(10))          # کد دریافتِ همین گروه
    due_at: Mapped[datetime | None] = mapped_column(UTCDateTime())       # موعد اجرای گروه
    window_id: Mapped[int | None] = mapped_column(ForeignKey("node_pickup_windows.id"),
                                                  index=True)            # بازهٔ دریافت انتخابی خریدار (v1.15)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    ready_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    delivered_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    delivered_by_id: Mapped[int | None] = mapped_column(Integer)
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    cancel_reason: Mapped[str | None] = mapped_column(Text)


class FulfillmentItem(Base):
    """تخصیص اقلام به گروه — هر قلم دقیقاً در یک گروه (یک مسیر اجرا)."""
    __tablename__ = "fulfillment_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("fulfillment_groups.id"), index=True, nullable=False)
    order_item_id: Mapped[int] = mapped_column(ForeignKey("order_items.id"),
                                               unique=True, index=True, nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)


class StockMovement(Base, TimestampMixin):
    """جابه‌جایی کالا بین محل فروشنده و گره — مبدا بلافاصله کم می‌شود؛
    مقصد فقط پس از تأیید دریافت قابل‌فروش/قابل‌تحویل می‌شود."""
    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True, nullable=False)
    owner_seller_profile_id: Mapped[int] = mapped_column(ForeignKey("seller_profiles.id"),
                                                         index=True, nullable=False)
    node_id: Mapped[int] = mapped_column(ForeignKey("fulfillment_nodes.id"), index=True, nullable=False)
    type: Mapped[str] = mapped_column(String(20), default=MovementType.send_to_node, nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    qty_confirmed: Mapped[int | None] = mapped_column(Integer)
    shortage_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=MovementStatus.in_transit,
                                        nullable=False, index=True)
    batch_ref: Mapped[str | None] = mapped_column(String(120))           # بچ/لات برای ردیابی
    note: Mapped[str | None] = mapped_column(Text)
    sent_by_id: Mapped[int | None] = mapped_column(Integer)
    received_by_id: Mapped[int | None] = mapped_column(Integer)
    received_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class CustodyPosition(Base, TimestampMixin):
    """موجودی نزد گره به تفکیک مالک × قلم × محل — مالکیت همیشه فروشنده است."""
    __tablename__ = "custody_positions"
    __table_args__ = (UniqueConstraint("node_id", "owner_seller_profile_id", "offer_id",
                                       name="uq_custody_position"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    node_id: Mapped[int] = mapped_column(ForeignKey("fulfillment_nodes.id"), index=True, nullable=False)
    owner_seller_profile_id: Mapped[int] = mapped_column(ForeignKey("seller_profiles.id"),
                                                         index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True, nullable=False)
    qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quarantined_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class CustodyEvent(Base):
    """رخداد زنجیرهٔ نگهداری — کسری به بازهٔ نگهداری نسبت داده می‌شود، نه خودکار به فروشنده/خریدار."""
    __tablename__ = "custody_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    node_id: Mapped[int] = mapped_column(ForeignKey("fulfillment_nodes.id"), index=True, nullable=False)
    owner_seller_profile_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)  # CustodyEventType
    qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    position_qty_after: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ref_movement_id: Mapped[int | None] = mapped_column(Integer)
    ref_group_id: Mapped[int | None] = mapped_column(Integer)
    note: Mapped[str | None] = mapped_column(Text)
    actor_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
