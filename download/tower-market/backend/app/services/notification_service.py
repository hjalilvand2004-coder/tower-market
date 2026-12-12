"""اعلان‌های درون‌برنامه‌ای — ارسال SMS/پوش در تولید از همین نقطه هوک می‌شود.

ساعات سکوت (v1.15): یادآوری غیرضروری در بازهٔ ۲۲–۸ شبانه‌روز ارسال نمی‌شود؛ ردیف اعلان
همان لحظه ساخته می‌شود اما «deliver_after» تا پایان سکوت تنظیم می‌شود و در فهرست/شمار
خوانده‌نشده‌ها تا موعد دیده نمی‌شود. اعلان‌های فوری (وضعیت سفارش/پرداخت/تحویل/اختلاف/
بازپرداخت) مستثنی‌اند. اعلان‌های وضعیت سفارش با عنوان عمومی و امن فرستنده می‌شوند تا
روی صفحهٔ قفل چیزی افشا نشود؛ جزئیات فقط داخل سامانه (payload) است.
"""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import Notification

# بازهٔ سکوت — ساعت محلی دستگاه (پرتیبل روی سیستم خود کاربر اجرا می‌شود)
QUIET_START_HOUR = 22
QUIET_END_HOUR = 8

# پیشوند نوع اعلان‌های فوری که از سکوت مستثنی‌اند
URGENT_PREFIXES = ("order.", "payment.", "fulfillment.", "dispute.", "wallet.",
                   "campaign.refunded", "auth.")


def _in_quiet_hours(now: datetime) -> bool:
    hour = now.hour
    if QUIET_START_HOUR > QUIET_END_HOUR:  # بازهٔ عبوری از نیمه‌شب
        return hour >= QUIET_START_HOUR or hour < QUIET_END_HOUR
    return QUIET_START_HOUR <= hour < QUIET_END_HOUR


def _next_quiet_end(now: datetime) -> datetime:
    """پایان نزدیک‌ترین بازهٔ سکوت بعد از «now»."""
    day = now.replace(hour=QUIET_END_HOUR, minute=0, second=0, microsecond=0)
    if now.hour >= QUIET_START_HOUR:  # سکوت امشب — تا ۸ صبح فردا
        day += timedelta(days=1)
    return day


def deliver_at_for(now: datetime, type_: str) -> datetime | None:
    """موعد تحویل اعلان — None یعنی بلافاصله."""
    if not _in_quiet_hours(now):
        return None
    if str(type_).startswith(URGENT_PREFIXES):
        return None
    return _next_quiet_end(now)


def notify(
    db: Session,
    user_ids: list[int] | int,
    *,
    type: str,
    title: str,
    body: str | None = None,
    market_id: int | None = None,
    payload: dict | None = None,
) -> None:
    ids = [user_ids] if isinstance(user_ids, int) else list(dict.fromkeys(user_ids))
    from app.core.security import now_utc
    deliver_after = deliver_at_for(now_utc(), type)
    for uid in ids:
        db.add(Notification(
            user_id=uid,
            market_id=market_id,
            type=type,
            title=title,
            body=body,
            payload=payload,
            deliver_after=deliver_after,
        ))
    # TODO(تولید): اتصال به سرویس SMS/پوش — فقط ردیف‌های deliver_after گذشته؛
    # برای صفحهٔ قفل فقط عنوان عمومی (title) ارسال شود نه body/payload.


def notify_market_admins(db: Session, market_id: int, **kwargs) -> None:
    from app.models import MarketRole, RoleAssignment
    ids = [ra.user_id for ra in db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id,
        RoleAssignment.role == MarketRole.market_admin,
        RoleAssignment.is_active == True,  # noqa: E712
    ).all()]
    if ids:
        notify(db, ids, market_id=market_id, **kwargs)


def order_status_title() -> str:
    """عنوان امن برای اعلان وضعیت سفارش — مناسب صفحهٔ قفل؛ بدون نام کالا/کد/واحد."""
    return "وضعیت سفارش شما تغییر کرد"
