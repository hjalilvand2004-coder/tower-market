"""اعلان‌های درون‌برنامه‌ای — ارسال SMS/پوش در تولید از همین نقطه هوک می‌شود."""
from sqlalchemy.orm import Session

from app.models import Notification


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
    for uid in ids:
        db.add(Notification(
            user_id=uid,
            market_id=market_id,
            type=type,
            title=title,
            body=body,
            payload=payload,
        ))
    # TODO(تولید): اتصال به سرویس SMS/پوش با همان payload


def notify_market_admins(db: Session, market_id: int, **kwargs) -> None:
    from app.models import MarketRole, RoleAssignment
    ids = [ra.user_id for ra in db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id,
        RoleAssignment.role == MarketRole.market_admin,
        RoleAssignment.is_active == True,  # noqa: E712
    ).all()]
    if ids:
        notify(db, ids, market_id=market_id, **kwargs)
