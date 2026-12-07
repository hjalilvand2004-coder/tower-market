"""پرداخت: تأیید idempotent (درگاه mock) و مشاهدهٔ وضعیت."""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser
from app.core.errors import NotFound, PermissionDenied
from app.core.idempotency import run_idempotent
from app.models import Order, Payment
from app.services import payment_service
from app.api.v1.serializers import serialize_payment

router = APIRouter(prefix="/payments", tags=["payments"])


def _owned_payment(db: Session, payment_id: int, user) -> Payment:
    payment = db.get(Payment, payment_id)
    if payment is None:
        raise NotFound("پرداخت یافت نشد")
    order = db.get(Order, payment.order_id)
    if order is None or order.buyer_id != user.id:
        raise PermissionDenied("این پرداخت متعلق به شما نیست")
    return payment


class VerifyIn(BaseModel):
    # درگاه mock: success (پیش‌فرض) یا fail برای شبیه‌سازی؛ در درگاه واقعی: authority/ref
    simulate: str | None = None


@router.post("/{payment_id}/verify")
def verify(payment_id: int, payload: VerifyIn, request: Request,
           db: Session = Depends(get_db), user: CurrentUser = None):
    payment = _owned_payment(db, payment_id, user)
    ip = request.client.host if request.client else None

    def _do() -> dict:
        return payment_service.verify_payment(db, payment, simulate=payload.simulate, ip=ip)

    response = run_idempotent(db, key=request.headers.get("Idempotency-Key"),
                              user_id=user.id, endpoint=f"payment.verify:{payment_id}",
                              execute=_do)
    db.commit()
    return response


@router.get("/{payment_id}")
def get_payment(payment_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    payment = _owned_payment(db, payment_id, user)
    return serialize_payment(payment)
