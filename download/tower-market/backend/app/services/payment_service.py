"""پرداخت و بازپرداخت — وضعیت پرداخت جدا از وضعیت سفارش و تسویه.

قواعد سند:
- پرداخت موفق فقط پس از تأیید سمت سرور ثبت می‌شود.
- callback تکراری هیچ سفارش یا تراکنش جدیدی نمی‌سازد (قفل وضعیت + شمارش callback).
- سفارش پرداخت‌نشده پس از مهلت منقضی می‌شود و رزرو موجودی آزاد می‌گردد (job).
- لغو/رد زیرسفارش → بازپرداخت جزئی همان بخش.
"""
import secrets
from datetime import timedelta

from sqlalchemy import func, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import Conflict, Gone
from app.core.security import now_utc
from app.models import (IntegrationDirection, IntegrationEvent, IntegrationEventStatus, Order,
                        OrderStatus, Payment, PaymentStatus, Refund, RefundStatus, LedgerAccount)
from app.services import audit_service, notification_service, governance_service


def create_payment(db: Session, order: Order, *, amount_rials: int) -> Payment:
    s = get_settings()
    payment = Payment(
        order_id=order.id,
        provider=s.payment_provider,
        provider_ref=f"MOCKPAY-{secrets.token_hex(8).upper()}",  # در درگاه واقعی: authority
        amount_rials=amount_rials,
        status=PaymentStatus.pending,
        expires_at=now_utc() + timedelta(minutes=s.payment_deadline_minutes),
    )
    db.add(payment)
    db.flush()
    return payment


def verify_payment(db: Session, payment: Payment, *, simulate: str | None = None,
                   ip: str | None = None) -> dict:
    """تأیید پرداخت — کاملاً idempotent: callback تکراری پاسخ قبلی را برمی‌گرداند
    و هیچ رکورد مالی جدیدی نمی‌سازد."""
    payment.callback_count += 1

    if payment.status in (PaymentStatus.success, PaymentStatus.partially_refunded,
                          PaymentStatus.refunded):
        return _already_processed(db, payment)

    if payment.status == PaymentStatus.expired:
        raise Gone("مهلت پرداخت گذشته است")
    if payment.status == PaymentStatus.failed:
        raise Conflict("پرداخت قبلاً ناموفق بوده؛ سفارش را دوباره ثبت کنید")
    if payment.expires_at < now_utc():
        payment.status = PaymentStatus.expired
        raise Gone("مهلت پرداخت گذشته است")

    if simulate == "fail":
        payment.status = PaymentStatus.failed
        payment.error_note = "شبیه‌سازی پرداخت ناموفق"
        raise Conflict("پرداخت ناموفق بود")

    # قفل اتمیک وضعیت: فقط اولین فراخوانی از pending → success می‌رود
    res = db.execute(
        update(Payment)
        .where(Payment.id == payment.id, Payment.status == PaymentStatus.pending)
        .values(status=PaymentStatus.success, paid_at=now_utc())
    )
    if res.rowcount == 0:
        db.flush()
        return _already_processed(db, db.get(Payment, payment.id))

    order = db.get(Order, payment.order_id)
    res_order = db.execute(
        update(Order)
        .where(Order.id == order.id, Order.status == OrderStatus.pending_payment)
        .values(status=OrderStatus.paid, paid_at=now_utc())
    )
    db.flush()

    notification_service.notify(
        db, order.buyer_id, type="payment.success", title="پرداخت موفق",
        body=f"پرداخت سفارش {order.order_number} با موفقیت انجام شد؛ فروشندگان در حال آماده‌سازی هستند.",
        market_id=order.market_id,
    )
    _notify_order_sellers(db, order.id, type="order.paid",
                          title="سفارش جدید پرداخت‌شده",
                          body=f"سفارش {order.order_number} پرداخت شد؛ منتظر پذیرش شما هستیم.")
    audit_service.log_action(db, action="payment.verify", market_id=order.market_id,
                             entity_type="payment", entity_id=payment.id,
                             after={"status": "success", "amount_rials": payment.amount_rials}, ip=ip)
    # رخداد حسابداری برای سامانهٔ مالی موجود (قرارداد اتصال مالی)
    db.add(IntegrationEvent(
        provider="mock", direction=IntegrationDirection.outbound,
        event_type="payment.captured", ref_id=payment.id,
        payload={"payment_id": payment.id, "order_number": order.order_number,
                 "amount_rials": payment.amount_rials, "provider_ref": payment.provider_ref},
        status=IntegrationEventStatus.pending, created_at=now_utc(),
    ))
    # دفتر مالی جدا (v1.7.0): وجوه خریداران → وجه در جریان؛ جدا از درآمد برج
    governance_service.post_entry(
        db, order.market_id, group=f"order:{order.order_number}",
        from_account=LedgerAccount.buyer_funds, to_account=LedgerAccount.escrow,
        amount=payment.amount_rials, note=f"پرداخت سفارش {order.order_number}",
        entity_type="order", entity_id=order.id)
    db.flush()
    return {"status": "success", "payment_id": payment.id,
            "payment_status": PaymentStatus.success,
            "order_id": order.id, "order_status": order.status}


def _already_processed(db: Session, payment: Payment) -> dict:
    """پاسخ callback تکراری — بدون ساخت هیچ رکورد جدیدی."""
    order = db.get(Order, payment.order_id)
    return {"status": "already_processed", "payment_id": payment.id,
            "payment_status": payment.status, "order_id": payment.order_id,
            "order_status": order.status if order else None}


def refunded_total(db: Session, payment_id: int) -> int:
    return db.query(func.coalesce(func.sum(Refund.amount_rials), 0)).filter(
        Refund.payment_id == payment_id,
        Refund.status.in_([RefundStatus.pending, RefundStatus.refunded]),
    ).scalar() or 0


def create_refund(db: Session, payment: Payment, *, seller_order_id: int | None = None,
                  amount_rials: int, reason: str | None = None,
                  created_by_id: int | None = None) -> Refund:
    already = refunded_total(db, payment.id)
    remaining = payment.amount_rials - already
    if amount_rials <= 0 or amount_rials > remaining:
        raise Conflict("مبلغ بازپرداخت نامعتبر است")

    refund = Refund(
        payment_id=payment.id,
        seller_order_id=seller_order_id,
        amount_rials=amount_rials,
        reason=reason,
        status=RefundStatus.pending,
        created_by_id=created_by_id,
    )
    db.add(refund)
    db.flush()

    # درگاه mock: بازپرداخت فوری. درگاه واقعی: فراخوانی API درگاه + provider_ref
    refund.provider_ref = f"RF-{secrets.token_hex(6).upper()}"
    refund.status = RefundStatus.refunded
    refund.processed_at = now_utc()

    total = refunded_total(db, payment.id)
    if total >= payment.amount_rials:
        payment.status = PaymentStatus.refunded
    else:
        payment.status = PaymentStatus.partially_refunded

    # پرداخت‌های کیف‌پولی: وجه دقیقاً به کیف پول خریدار بازمی‌گردد (ابتدا جبران اعتبار)
    if payment.provider == "wallet":
        from app.services import wallet_service
        wallet_service.receive_refund(db, payment, amount_rials)

    audit_service.log_action(db, action="refund.create", entity_type="refund",
                             entity_id=refund.id,
                             after={"amount_rials": amount_rials,
                                    "seller_order_id": seller_order_id, "reason": reason})
    return refund


def _notify_order_sellers(db: Session, order_id: int, *, type: str, title: str, body: str) -> None:
    from app.models import OrderItem, SellerOrder, SellerProfile
    seller_user_ids = (
        db.query(SellerProfile.user_id)
        .join(SellerOrder, SellerOrder.seller_profile_id == SellerProfile.id)
        .join(OrderItem, OrderItem.seller_order_id == SellerOrder.id)
        .filter(SellerOrder.order_id == order_id)
        .distinct().all()
    )
    ids = [row[0] for row in seller_user_ids]
    if ids:
        notification_service.notify(db, ids, type=type, title=title, body=body)
