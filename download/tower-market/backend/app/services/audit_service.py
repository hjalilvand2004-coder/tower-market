"""ثبت رخدادهای حساس — بدون commit؛ فراخواننده تراکنش را می‌بندد."""
from sqlalchemy.orm import Session

from app.models import AuditLog, User


def log_action(
    db: Session,
    *,
    action: str,
    market_id: int | None = None,
    actor: User | None = None,
    actor_role: str | None = None,
    entity_type: str | None = None,
    entity_id: int | None = None,
    before: dict | None = None,
    after: dict | None = None,
    ip: str | None = None,
) -> None:
    db.add(AuditLog(
        market_id=market_id,
        actor_id=actor.id if actor else None,
        actor_role=actor_role or ("super_admin" if actor and actor.is_super_admin else None),
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before=before,
        after=after,
        ip=ip,
    ))
