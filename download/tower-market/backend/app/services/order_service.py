"""چرخهٔ سفارش: پذیرش، آماده‌سازی، تحویل با کد، لغو/رد با بازپرداخت جزئی، انقضای پرداخت.

قواعد سند:
- زیرسفارش‌ها مستقل‌اند؛ لغو یک فروشنده بقیه را نمی‌شکند (بازپرداخت جزئی همان بخش).
- رزرو موجودی در شکست/انقضای پرداخت آزاد می‌شود.
- کد تحویل فقط برای انجام تحویل استفاده می‌شود.
"""
import secrets
from datetime import timedelta

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Gone, NotFound, PermissionDenied
from app.core.security import generate_numeric_code, now_utc
from app.models import (Delivery, DeliveryStatus, InventoryReservation, Order, OrderItem,
                        OrderStatus, Payment, PaymentStatus, ReservationStatus, SellerOrder,
                        SellerOrderStatus, SellerProfile, SupplyItemStatus, SupplySource, User)
from app.services import (audit_service, integration_service, inventory_service,
                          notification_service, payment_service, settlement_service)


# ---------------------------------------------------------------- helpers
def get_buyer_order(db: Session, order_id: int, user: User) -> Order:
    order = db.get(Order, order_id)
    if order is None or order.buyer_id != user.id:
        raise NotFound("سفارش یافت نشد")  # شناسهٔ سفارش دیگران هم 404 می‌دهد
    return order


def get_seller_order(db: Session, seller_order_id: int, user: User,
                     *, as_seller: bool = True) -> SellerOrder:
    sub = db.get(SellerOrder, seller_order_id)
    if sub is None:
        raise NotFound("زیرسفارش یافت نشد")
    if as_seller:
        from app.models import SellerProfile
        profile = db.get(SellerProfile, sub.seller_profile_id)
        if profile is None or profile.user_id != user.id:
            raise PermissionDenied("این زیرسفارش متعلق به شما نیست")
    return sub


def get_sub_delivery(db: Session, sub: SellerOrder) -> Delivery:
    d = db.query(Delivery).filter(Delivery.seller_order_id == sub.id).first()
    if d is None:
        raise NotFound("اطلاعات تحویل یافت نشد")
    return d


def release_item(db: Session, item: OrderItem) -> None:
    res = db.query(InventoryReservation).filter(
        InventoryReservation.order_item_id == item.id,
        InventoryReservation.status == ReservationStatus.reserved,
    ).first()
    if res is None:
        return
    res.status = ReservationStatus.released
    res.released_at = now_utc()
    if item.supply_source == SupplySource.seller_own:
        inventory_service.release_own(db, item.offer_id, item.qty)
    elif item.supply_external_ref and item.supply_status == SupplyItemStatus.auto_reserve:
        integration_service.release_supply(db, item.supply_external_ref)


def release_sub_order(db: Session, sub: SellerOrder) -> None:
    for item in db.query(OrderItem).filter(OrderItem.seller_order_id == sub.id).all():
        release_item(db, item)


def maybe_complete_order(db: Session, order: Order) -> None:
    """تکمیل سفارش وقتی همهٔ زیرسفارش‌ها تحویل شده‌اند — عمومی تا گروه‌های گره هم صدا بزنند."""
    subs = db.query(SellerOrder).filter(SellerOrder.order_id == order.id).all()
    if subs and all(s.status == SellerOrderStatus.delivered for s in subs):
        order.status = OrderStatus.completed
        order.completed_at = now_utc()
        notification_service.notify(
            db, order.buyer_id, type="order.completed", title="سفارش تکمیل شد",
            body=f"همهٔ بخش‌های سفارش {order.order_number} تحویل شد.",
            market_id=order.market_id, payload={"order_id": order.id},
        )


def _refund_sub(db: Session, sub: SellerOrder, *, reason: str | None, by_id: int | None) -> None:
    payment = db.query(Payment).filter(Payment.order_id == sub.order_id,
                                       Payment.status.in_([PaymentStatus.success,
                                                           PaymentStatus.partially_refunded,
                                                           PaymentStatus.refunded])).first()
    if payment is None:
        return
    payment_service.create_refund(db, payment, seller_order_id=sub.id,
                                  amount_rials=sub.total_rials, reason=reason,
                                  created_by_id=by_id)


# ---------------------------------------------------------------- buyer
def buyer_cancel_order(db: Session, order: Order, user: User) -> Order:
    if order.status == OrderStatus.pending_payment:
        order.status = OrderStatus.cancelled
        order.cancelled_at = now_utc()
        for item in db.query(OrderItem).filter(OrderItem.order_id == order.id).all():
            release_item(db, item)
        db.execute(update(Payment)
                   .where(Payment.order_id == order.id, Payment.status == PaymentStatus.pending)
                   .values(status=PaymentStatus.expired))
        db.flush()
        audit_service.log_action(db, action="order.cancel", market_id=order.market_id, actor=user,
                                 entity_type="order", entity_id=order.id,
                                 after={"status": "cancelled", "phase": "pre_payment"})
        return order

    if order.status == OrderStatus.paid:
        subs = db.query(SellerOrder).filter(SellerOrder.order_id == order.id).all()
        if any(s.status != SellerOrderStatus.pending_accept for s in subs):
            raise Conflict("برای لغو کل سفارش، همهٔ فروشندگان باید هنوز سفارش را نپذیرفته باشند؛ "
                           "می‌توانید زیرسفارشِ هر فروشنده را جداگانه لغو کنید")
        payment = db.query(Payment).filter(Payment.order_id == order.id,
                                           Payment.status == PaymentStatus.success).first()
        for s in subs:
            s.status = SellerOrderStatus.cancelled
            s.closed_at = now_utc()
            s.close_reason = "لغو توسط خریدار"
            release_sub_order(db, s)
        if payment is not None:
            payment_service.create_refund(db, payment, seller_order_id=None,
                                          amount_rials=order.total_rials,
                                          reason="لغو کامل سفارش", created_by_id=user.id)
        order.status = OrderStatus.cancelled
        order.cancelled_at = now_utc()
        db.flush()
        audit_service.log_action(db, action="order.cancel", market_id=order.market_id, actor=user,
                                 entity_type="order", entity_id=order.id,
                                 after={"status": "cancelled", "phase": "post_payment"})
        return order

    raise Conflict("این سفارش در وضعیت فعلی قابل لغو نیست")


def buyer_cancel_seller_order(db: Session, sub: SellerOrder, user: User) -> SellerOrder:
    if sub.status not in (SellerOrderStatus.pending_accept, SellerOrderStatus.accepted,
                          SellerOrderStatus.preparing):
        raise Conflict("این زیرسفارش در وضعیت فعلی قابل لغو نیست")
    sub.status = SellerOrderStatus.cancelled
    sub.closed_at = now_utc()
    sub.close_reason = "لغو توسط خریدار"
    release_sub_order(db, sub)
    _refund_sub(db, sub, reason="لغو زیرسفارش توسط خریدار", by_id=user.id)

    order = db.get(Order, sub.order_id)
    _maybe_cancel_order_if_all_subs_closed(db, order)
    profile_user = settlement_service.seller_user_id(db, sub.seller_profile_id)
    notification_service.notify(
        db, profile_user, type="seller_order.cancelled", title="لغو زیرسفارش",
        body=f"خریدار زیرسفارش {sub.sub_number} را لغو کرد؛ موجودی آزاد و مبلغ بازپرداخت شد.",
        market_id=sub.market_id, payload={"seller_order_id": sub.id},
    )
    db.flush()
    audit_service.log_action(db, action="seller_order.cancel", market_id=sub.market_id, actor=user,
                             entity_type="seller_order", entity_id=sub.id,
                             after={"status": "cancelled"})
    return sub


def _maybe_cancel_order_if_all_subs_closed(db: Session, order: Order) -> None:
    subs = db.query(SellerOrder).filter(SellerOrder.order_id == order.id).all()
    closed = {SellerOrderStatus.cancelled, SellerOrderStatus.rejected}
    if all(s.status in closed for s in subs):
        order.status = OrderStatus.cancelled
        order.cancelled_at = order.cancelled_at or now_utc()


# ---------------------------------------------------------------- seller
def seller_accept(db: Session, sub: SellerOrder, user: User) -> dict:
    if sub.status != SellerOrderStatus.pending_accept:
        raise Conflict("این زیرسفارش قبلاً پذیرش یا بسته شده است")
    sub.status = SellerOrderStatus.accepted
    sub.accepted_at = now_utc()

    warnings: list[str] = []
    for item in db.query(OrderItem).filter(OrderItem.seller_order_id == sub.id).all():
        if item.supply_source == SupplySource.seller_own:
            inventory_service.consume_own(db, item.offer_id, item.qty)
            res = db.query(InventoryReservation).filter(
                InventoryReservation.order_item_id == item.id,
                InventoryReservation.status == ReservationStatus.reserved).first()
            if res:
                res.status = ReservationStatus.consumed
        else:
            # درخواست تأمین از زنجیره — قطعی سرویس هرگز موفقیت کاذب نمی‌سازد
            try:
                product = item.product
                ref = integration_service.create_supply_request_for_item(db, item=item, product=product)
                item.supply_external_ref = ref
                item.supply_status = SupplyItemStatus.pending_supply
            except Exception as exc:  # noqa: BLE001
                item.supply_status = SupplyItemStatus.failed
                warnings.append(f"تأمین «{item.title}» ناموفق بود: {exc}")

    settlement_service.create_for_seller_order(db, sub)

    order = db.get(Order, sub.order_id)
    notification_service.notify(
        db, order.buyer_id, type="seller_order.accepted", title="سفارش پذیرفته شد",
        body=f"فروشنده زیرسفارش {sub.sub_number} را پذیرفت و آماده‌سازی شروع می‌شود.",
        market_id=sub.market_id, payload={"seller_order_id": sub.id},
    )
    db.flush()
    # ── قلاب اعتبار چندبعدی: پذیرش موفق سفارش → دقت موجودی ──
    from app.services import reputation_service as _rep
    _sp = db.get(SellerProfile, sub.seller_profile_id)
    if _sp is not None:
        _rep.record_event(db, sub.market_id, _sp.user_id, "sales_performance",
                          "inventory_accuracy", 100, order_id=sub.id,
                          counterparty_id=order.buyer_id, note="پذیرش موفق سفارش")
        _rep.compute_snapshot(db, sub.market_id, _sp.user_id, "sales_performance")
    audit_service.log_action(db, action="seller_order.accept", market_id=sub.market_id, actor=user,
                             entity_type="seller_order", entity_id=sub.id,
                             after={"status": "accepted", "warnings": warnings})
    return {"seller_order": sub, "warnings": warnings}


def seller_reject(db: Session, sub: SellerOrder, user: User, *, reason: str | None) -> SellerOrder:
    if sub.status != SellerOrderStatus.pending_accept:
        raise Conflict("رد فقط پیش از پذیرش امکان دارد")
    sub.status = SellerOrderStatus.rejected
    sub.closed_at = now_utc()
    sub.close_reason = reason or "رد توسط فروشنده"
    release_sub_order(db, sub)
    _refund_sub(db, sub, reason=reason, by_id=user.id)

    order = db.get(Order, sub.order_id)
    _maybe_cancel_order_if_all_subs_closed(db, order)
    notification_service.notify(
        db, order.buyer_id, type="seller_order.rejected", title="سفارش رد شد",
        body=f"فروشنده زیرسفارش {sub.sub_number} را رد کرد؛ مبلغ همان بخش بازپرداخت می‌شود.",
        market_id=sub.market_id, payload={"seller_order_id": sub.id},
    )
    db.flush()
    # ── قلاب اعتبار: رد سفارش پیش از پذیرش → دقت موجودی (مسئولیت فروشنده) ──
    from app.services import reputation_service as _rep
    _sp = db.get(SellerProfile, sub.seller_profile_id)
    if _sp is not None:
        _rep.record_event(db, sub.market_id, _sp.user_id, "sales_performance",
                          "inventory_accuracy", 0, order_id=sub.id,
                          counterparty_id=order.buyer_id, note="رد سفارش توسط فروشنده")
        _rep.compute_snapshot(db, sub.market_id, _sp.user_id, "sales_performance")
    audit_service.log_action(db, action="seller_order.reject", market_id=sub.market_id, actor=user,
                             entity_type="seller_order", entity_id=sub.id, after={"reason": reason})
    return sub


def seller_mark_preparing(db: Session, sub: SellerOrder, user: User) -> SellerOrder:
    if sub.status != SellerOrderStatus.accepted:
        raise Conflict("برای آماده‌سازی، سفارش باید پذیرفته شده باشد")
    sub.status = SellerOrderStatus.preparing
    db.flush()
    return sub


def seller_mark_ready(db: Session, sub: SellerOrder, user: User) -> SellerOrder:
    if sub.status not in (SellerOrderStatus.accepted, SellerOrderStatus.preparing):
        raise Conflict("این زیرسفارش در وضعیت آماده‌سازی نیست")
    sub.status = SellerOrderStatus.ready
    sub.ready_at = now_utc()
    delivery = get_sub_delivery(db, sub)
    if delivery.delivery_code is None:
        delivery.delivery_code = generate_numeric_code(6)  # کد تحویل — خریدار به تحویل‌دهنده می‌دهد
    delivery.status = DeliveryStatus.assigned

    order = db.get(Order, sub.order_id)
    notification_service.notify(
        db, order.buyer_id, type="seller_order.ready", title="آمادهٔ تحویل",
        body=f"زیرسفارش {sub.sub_number} آماده تحویل است؛ کد تحویل در صفحهٔ سفارش نمایش داده می‌شود.",
        market_id=sub.market_id, payload={"seller_order_id": sub.id},
    )
    db.flush()
    audit_service.log_action(db, action="seller_order.ready", market_id=sub.market_id, actor=user,
                             entity_type="seller_order", entity_id=sub.id,
                             after={"status": "ready"})
    return sub


def confirm_delivery(db: Session, sub: SellerOrder, *, code: str, actor: User) -> SellerOrder:
    if sub.status != SellerOrderStatus.ready:
        raise Conflict("سفارش آمادهٔ تحویل نیست")
    delivery = get_sub_delivery(db, sub)
    delivery.attempts += 1
    if delivery.attempts > 10:
        raise Gone("سقف تلاش برای کد تحویل پر شده؛ با مدیریت برج تماس بگیرید")
    if not code or code.strip() != (delivery.delivery_code or ""):
        raise Conflict("کد تحویل نادرست است")

    sub.status = SellerOrderStatus.delivered
    sub.delivered_at = now_utc()
    delivery.status = DeliveryStatus.delivered
    delivery.delivered_at = now_utc()

    order = db.get(Order, sub.order_id)
    maybe_complete_order(db, order)
    notification_service.notify(
        db, order.buyer_id, type="seller_order.delivered", title="تحویل شد",
        body=f"زیرسفارش {sub.sub_number} تحویل داده شد.",
        market_id=sub.market_id, payload={"seller_order_id": sub.id},
    )
    db.flush()
    # ── قلاب اعتبار: تحویل موفق در محدودهٔ مسئولیت فروشنده ──
    from app.services import reputation_service as _rep
    _sp = db.get(SellerProfile, sub.seller_profile_id)
    if _sp is not None:
        _rep.record_event(db, sub.market_id, _sp.user_id, "sales_performance",
                          "on_time_delivery", 100, order_id=sub.id,
                          counterparty_id=order.buyer_id, note="تحویل ثبت‌شدهٔ موفق")
        _rep.compute_snapshot(db, sub.market_id, _sp.user_id, "sales_performance")
    audit_service.log_action(db, action="seller_order.delivered", market_id=sub.market_id,
                             actor=actor, entity_type="seller_order", entity_id=sub.id,
                             after={"status": "delivered"})
    return sub


def report_delivery_failure(db: Session, sub: SellerOrder, actor: User,
                            *, reason: str) -> Delivery:
    if sub.status != SellerOrderStatus.ready:
        raise Conflict("سفارش آمادهٔ تحویل نیست")
    delivery = get_sub_delivery(db, sub)
    delivery.status = DeliveryStatus.failed
    delivery.failed_at = now_utc()
    delivery.fail_reason = reason
    delivery.attempts += 1
    # ── قلاب اعتبار: تأخیر/شکست تحویل — مسئولیت واقعی تفکیک می‌شود ──
    from app.services import reputation_service as _rep
    _sp = db.get(SellerProfile, sub.seller_profile_id)
    if _sp is not None:
        _is_agent = (sub.delivery or {}).get("method") == "agent"
        _rep.record_event(db, sub.market_id, _sp.user_id, "sales_performance",
                          "on_time_delivery", 0, order_id=sub.id,
                          counterparty_id=db.get(Order, sub.order_id).buyer_id,
                          excluded=_is_agent,
                          exclusion_reason="agent_delay" if _is_agent else None,
                          note=reason[:300])
        _rep.compute_snapshot(db, sub.market_id, _sp.user_id, "sales_performance")
    notification_service.notify(
        db, db.get(Order, sub.order_id).buyer_id, type="delivery.failed", title="تحویل ناموفق",
        body=f"تحویل زیرسفارش {sub.sub_number} ناموفق بود: {reason}",
        market_id=sub.market_id,
    )
    db.flush()
    audit_service.log_action(db, action="delivery.fail", market_id=sub.market_id, actor=actor,
                             entity_type="delivery", entity_id=delivery.id,
                             after={"reason": reason})
    return delivery


# ---------------------------------------------------------------- delivery agent
def agent_pick(db: Session, sub: SellerOrder, actor: User) -> Delivery:
    delivery = get_sub_delivery(db, sub)
    if delivery.method != "agent":
        raise Conflict("این سفارش برای تحویل توسط نماینده نیست")
    if sub.status != SellerOrderStatus.ready:
        raise Conflict("سفارش آماده نیست")
    delivery.status = DeliveryStatus.picked
    delivery.picked_at = now_utc()
    delivery.assigned_agent_id = actor.id
    db.flush()
    return delivery


def agent_deliver(db: Session, sub: SellerOrder, actor: User, *, code: str) -> Delivery:
    confirm_delivery(db, sub, code=code, actor=actor)
    # ── قلاب اعتبار: همکاری اجرایی نمایندهٔ تحویل ──
    from app.services import reputation_service as _rep
    _rep.record_event(db, sub.market_id, actor.id, "executive_cooperation",
                      "delivery_cooperation", 100, order_id=sub.id,
                      note="تحویل موفق به‌نمایندگی")
    _rep.compute_snapshot(db, sub.market_id, actor.id, "executive_cooperation")
    return get_sub_delivery(db, sub)


# ---------------------------------------------------------------- expiry job
def expire_unpaid_orders(db: Session) -> int:
    """سفارش پرداخت‌نشده پس از مهلت منقضی می‌شود و رزروها آزاد می‌شوند."""
    now = now_utc()
    expired_payments = db.query(Payment).filter(
        Payment.status == PaymentStatus.pending, Payment.expires_at < now).all()
    count = 0
    for payment in expired_payments:
        res = db.execute(update(Payment)
                         .where(Payment.id == payment.id, Payment.status == PaymentStatus.pending)
                         .values(status=PaymentStatus.expired))
        if res.rowcount == 0:
            continue  # همین لحظه پرداخت تأیید شده
        order = db.get(Order, payment.order_id)
        res_order = db.execute(update(Order)
                               .where(Order.id == order.id, Order.status == OrderStatus.pending_payment)
                               .values(status=OrderStatus.expired, expired_at=now))
        if res_order.rowcount:
            for item in db.query(OrderItem).filter(OrderItem.order_id == order.id).all():
                release_item(db, item)
            notification_service.notify(
                db, order.buyer_id, type="order.expired", title="سفارش منقضی شد",
                body=f"مهلت پرداخت سفارش {order.order_number} تمام شد و رزرو موجودی آزاد گردید.",
                market_id=order.market_id,
            )
            count += 1
    db.flush()
    return count
