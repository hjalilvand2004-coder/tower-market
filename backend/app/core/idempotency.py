"""پشتیبانی Idempotency-Key برای عملیات تکرارپذیر (checkout، verify پرداخت).

کلید + کاربر + endpoint یکتاست؛ پاسخ اول ذخیره و در تکرار بازگردانده می‌شود
— بدون اجرای دوباره و بدون رکورد تکراری.
"""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import IdempotencyKey


def run_idempotent(db: Session, *, key: str | None, user_id: int, endpoint: str,
                   execute) -> dict:
    """execute: تابع بدون آرگومان که dict پاسخ را می‌سازد (همان تراکنش ذخیره می‌شود)."""
    if not key:
        return execute()
    key = key.strip()[:80]

    existing = db.query(IdempotencyKey).filter(
        IdempotencyKey.key == key, IdempotencyKey.user_id == user_id,
        IdempotencyKey.endpoint == endpoint,
    ).first()
    if existing is not None:
        return {"_idempotent_replay": True, **(existing.response_body or {})}

    body = execute()
    db.add(IdempotencyKey(key=key, user_id=user_id, endpoint=endpoint,
                          response_status=200, response_body=body))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        existing = db.query(IdempotencyKey).filter(
            IdempotencyKey.key == key, IdempotencyKey.user_id == user_id,
            IdempotencyKey.endpoint == endpoint,
        ).first()
        if existing is None:
            raise
        return {"_idempotent_replay": True, **(existing.response_body or {})}
    return body
