"""ثبت سفارش (چک‌اوت) — قلب هم‌زمانی سامانه.

- اقلام به تفکیک فروشنده جدا می‌شود؛ یک سفارش مادر و زیرسفارش‌های مستقل ساخته می‌شود.
- قیمت و مشخصات هر قلم در لحظهٔ خرید snapshot می‌شود.
- موجودی با رزرو اتمیک کنترل می‌شود؛ شکست هر قلم → آزادسازی/جبران و توقف کل عملیات.
- تأمین از زنجیره: قطعی سرویس = خطای شفاف، هرگز موفقیت کاذب نیست.
"""
import secrets
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import Conflict, NotFound, ValidationError
from app.core.security import now_utc
from app.models import (Cart, CartItem, CartStatus, Delivery, DeliveryMethod, DeliveryStatus,
                        MarketRules, Membership, MembershipStatus, NodeService, Offer,
                        OfferStatus, Order, OrderItem, OrderStatus, SellerOrder,
                        SellerOrderStatus, SellerProfile, SellerProfileStatus,
                        SupplyItemStatus, SupplySource)
from app.services import (audit_service, cart_service, fulfillment_service, governance_service,
                          integration_service, inventory_service, membership_service,
                          notification_service, payment_service)


def _generate_order_number() -> str:
    return f"T{now_utc():%y%m%d}-{secrets.token_hex(3).upper()}"


def checkout(db: Session, market, buyer, *, items: list[dict] | None = None,
             deliveries: list[dict] | None = None, buyer_note: str | None = None,
             item_paths: list[dict] | None = None) -> Order:
    rules = market.rules
    if rules is None:
        rules = MarketRules(market_id=market.id)
        db.add(rules)
        db.flush()

    # ---------- ۱) گردآوری اقلام (از سبد یا صریح)
    if not items:
        cart = cart_service.get_active_cart(db, market.id, buyer.id, create=False)
        if cart is None:
            raise ValidationError("سبد خرید خالی است")
        cart_items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
        if not cart_items:
            raise ValidationError("سبد خرید خالی است")
        items = [{"offer_id": ci.offer_id, "qty": ci.qty} for ci in cart_items]
    else:
        cart = cart_service.get_active_cart(db, market.id, buyer.id, create=False)

    # مسیر اجرای هر قلم (گره انجام سفارش) — انتخاب صریح خریدار پیش از پرداخت (v1.13)
    # window_id (v1.15): بازهٔ دریافت انتخابی در فروشگاه برج — ظرفیت واقعی
    if item_paths:
        path_map = {int(p.get("offer_id") or 0): (
            {"node_id": (int(p["node_id"]) if p.get("node_id") else None),
             "window_id": (int(p["window_id"]) if p.get("window_id") else None)})
            for p in item_paths}
        for raw in items:
            if int(raw.get("offer_id") or 0) in path_map:
                raw["node_id"] = path_map[int(raw.get("offer_id") or 0)]["node_id"]
                raw["window_id"] = path_map[int(raw.get("offer_id") or 0)]["window_id"]

    # ---------- ۲) اعتبارسنجی عرضه‌ها و گروه‌بندی بر اساس فروشنده
    offers_by_seller: dict[int, list[dict]] = {}
    for raw in items:
        offer = db.get(Offer, int(raw.get("offer_id") or 0))
        if offer is None or offer.market_id != market.id:
            raise NotFound("یکی از عرضه‌ها در این بازار یافت نمی‌شود")
        if offer.status != OfferStatus.active:
            raise ValidationError("یکی از عرضه‌ها دیگر فعال نیست؛ سبد را به‌روز کنید")
        profile = db.get(SellerProfile, offer.seller_profile_id)
        if profile is None or profile.status != SellerProfileStatus.approved:
            raise ValidationError("فروشندهٔ یکی از اقلام فعال نیست")

        qty = int(raw.get("qty") or 0)
        if qty < offer.min_order_qty:
            raise ValidationError(f"حداقل خرید برای «عرضه {offer.id}» {offer.min_order_qty} است")
        if offer.max_order_qty and qty > offer.max_order_qty:
            raise ValidationError(f"حداکثر خرید برای «عرضه {offer.id}» {offer.max_order_qty} است")

        offers_by_seller.setdefault(offer.seller_profile_id, []).append(
            {"offer": offer, "qty": qty, "node_id": int(raw["node_id"]) if raw.get("node_id") else None,
             "window_id": int(raw["window_id"]) if raw.get("window_id") else None})

    if not offers_by_seller:
        raise ValidationError("هیچ قلمی برای ثبت سفارش وجود ندارد")

    # ---------- ۲.۲) اعتبارسنجی زودهنگام مسیر گره — پیش از هر رزرو (fail-fast)
    from app.models import FulfillmentNode
    for lines in offers_by_seller.values():
        for line in lines:
            if not line.get("node_id"):
                continue
            node = db.get(FulfillmentNode, int(line["node_id"]))
            if node is None or not node.is_active or node.market_id != market.id:
                raise ValidationError("گره انتخابی برای یکی از اقلام فعال نیست")
            if fulfillment_service._capability_for_offer(
                    db, node.id, NodeService.delivery_point, line["offer"]) is None:
                raise ValidationError(f"گره «{node.name}» برای دستهٔ یکی از اقلام مجاز نیست")
            if fulfillment_service.active_agreement(db, line["offer"].seller_profile_id, node.id) is None:
                raise ValidationError(
                    f"توافق نسخه‌دار فروشنده با گره «{node.name}» برای سفارش‌های جدید معتبر نیست")
            # بازهٔ دریافت — اعتبارسنجی زودهنگام پیش از هر رزرو موجودی (v1.15)
            if line.get("window_id"):
                from app.models import NodePickupWindow
                win = db.get(NodePickupWindow, int(line["window_id"]))
                if win is None or win.node_id != node.id:
                    raise ValidationError("بازهٔ دریافت انتخابی با گره اقلام هم‌خوان نیست")
                if not win.is_active or win.ends_at <= now_utc():
                    raise ValidationError("بازهٔ دریافت انتخابی فعال نیست یا گذشته است")

    # ---------- ۲.۵) گِیت حکمرانی: پذیرش منشور نسخه‌دار + محدودیت تعامل محرمانه (v1.7.0)
    missing = governance_service.ensure_policy_accepted(db, market.id, buyer, ["conduct", "financial"])
    if missing:
        raise Conflict("برای ثبت سفارش، ابتدا مقررات فعال بازار را بپذیرید (منشور رفتار و مقررات مالی)")
    governance_service.guard_new_order(
        db, market.id, buyer.id,
        [db.get(SellerProfile, pid).user_id for pid in offers_by_seller])

    # ---------- ۳) اطلاعات تحویل هر فروشنده
    delivery_map = {int(d.get("seller_profile_id") or 0): d for d in (deliveries or [])}
    membership = db.query(Membership).filter(
        Membership.market_id == market.id, Membership.user_id == buyer.id,
        Membership.status == MembershipStatus.active,
    ).first()

    # ---------- ۴) رزرو موجودی (اتمیک) + ساخت اقلام با snapshot
    supply_reserved: list[str] = []
    try:
        order = Order(market_id=market.id, buyer_id=buyer.id,
                      order_number=_generate_order_number(),
                      status=OrderStatus.pending_payment, currency="IRR",
                      buyer_note=buyer_note)
        db.add(order)
        db.flush()  # id برای شمارهٔ زیرسفارش

        for seq, (seller_profile_id, lines) in enumerate(ordered_sellers(offers_by_seller), start=1):
            profile = db.get(SellerProfile, seller_profile_id)
            node_lines = [l for l in lines if l.get("node_id")]
            dinfo = delivery_map.get(seller_profile_id)
            if dinfo is None:
                if len(node_lines) == len(lines):
                    dinfo = {}  # همهٔ اقلام از گره دریافت می‌شوند — نشانی درب لازم نیست
                else:
                    raise ValidationError(f"اطلاعات تحویل برای فروشنده «{profile.display_name}» مشخص نشده است")
            method = dinfo.get("method") or (rules.delivery_methods or ["door"])[0]
            if method not in rules.delivery_methods:
                raise ValidationError("روش تحویل انتخابی در این بازار فعال نیست")
            for line in lines:
                if line.get("node_id"):
                    continue  # مسیر گروه‌های گره مستقل از روش تحویل زیرسفارش است
                if method not in (line["offer"].delivery_methods or []):
                    raise ValidationError(
                        f"فروشندهٔ «{profile.display_name}» روش تحویل انتخابی را برای یکی از اقلام پشتیبانی نمی‌کند")

            items_total = 0
            fee = 0
            for line in lines:
                items_total += line["offer"].price_rials * line["qty"]
                fee = max(fee, line["offer"].delivery_fee_rials)
            if any(l["offer"].free_delivery_over_rials and
                   items_total >= l["offer"].free_delivery_over_rials for l in lines):
                fee = 0

            sub = SellerOrder(
                order_id=order.id, market_id=market.id, seller_profile_id=seller_profile_id,
                sub_number=f"{order.order_number}-{seq:02d}",
                status=SellerOrderStatus.pending_accept,
                items_total_rials=items_total, delivery_fee_rials=fee,
                total_rials=items_total + fee,
                delivery={"method": str(method), "address_text": dinfo.get("address_text"),
                          "unit_number": dinfo.get("unit_number") or
                          (membership.unit.unit_number if membership and membership.unit else None),
                          "slot": dinfo.get("slot")},
                buyer_note=buyer_note,
            )
            db.add(sub)
            db.flush()

            line_records = []
            for line in lines:
                offer = line["offer"]
                qty = line["qty"]
                product = offer.product

                # رزرو موجودی — قبل از ساخت قلم؛ خطا = توقف کل عملیات
                if offer.supply_source == SupplySource.seller_own:
                    inventory_service.reserve_own(db, offer, qty)
                else:
                    if not rules.allow_supply_chain:
                        raise ValidationError("فروش از زنجیرهٔ تأمین در این بازار غیرفعال است")
                    ref = integration_service.reserve_supply(
                        db, product=product, qty=qty,
                        idempotency_key=f"reserve:{buyer.id}:{offer.id}:{qty}:{secrets.token_hex(4)}")
                    supply_reserved.append(ref)

                item = OrderItem(
                    order_id=order.id, seller_order_id=sub.id, offer_id=offer.id,
                    product_id=product.id, variant_id=offer.variant_id,
                    title=product.title,
                    variant_label=(offer.variant.label if offer.variant else None),
                    unit_label=product.unit_label,
                    image_url=(product.images or [None])[0],
                    qty=qty, unit_price_rials=offer.price_rials,
                    total_price_rials=offer.price_rials * qty,
                    supply_source=offer.supply_source,
                    supply_status=SupplyItemStatus.auto_reserve,
                    supply_external_ref=ref if offer.supply_source == SupplySource.supply_chain else None,
                    created_at=now_utc(),
                )
                db.add(item)
                db.flush()
                line_records.append({**line, "item_id": item.id})

                inventory_service.create_reservation(
                    db, market_id=market.id, offer_id=offer.id, order_item_id=item.id,
                    qty=qty, expires_at=now_utc() + timedelta(
                        minutes=get_settings().payment_deadline_minutes))
                if offer.supply_source == SupplySource.supply_chain:
                    from app.models import ExternalMapping
                    db.add(ExternalMapping(provider="mock", entity_type="reservation",
                                           internal_id=item.id, external_id=item.supply_external_ref))

            db.add(Delivery(
                seller_order_id=sub.id, market_id=market.id, method=str(method),
                status=DeliveryStatus.pending,
                address_text=dinfo.get("address_text"),
                unit_number=dinfo.get("unit_number") or
                (membership.unit.unit_number if membership and membership.unit else None),
                contact_name=(membership.full_name if membership else buyer.full_name),
                contact_phone=buyer.phone,
                slot=dinfo.get("slot"),
            ))
            order.subtotal_rials += items_total
            order.delivery_total_rials += fee

            # گروه‌های اجرا (گره انجام سفارش) — نرخ خدمت همین‌جا snapshot می‌شود (v1.13)
            order.node_fee_total_rials += fulfillment_service.create_groups_for_sub(
                db, sub, line_records)

        order.total_rials = (order.subtotal_rials + order.delivery_total_rials
                             + order.node_fee_total_rials)
        db.flush()

        # ---------- ۵) پرداخت (در انتظار) با مهلت انقضا
        payment_service.create_payment(db, order, amount_rials=order.total_rials)
    except Exception:
        # جبران رزروهای بیرونی (در provider واقعی، state خارج از تراکنش ماست)
        for ref in supply_reserved:
            try:
                integration_service.release_supply(db, ref)
            except Exception:  # noqa: BLE001
                pass
        raise

    # ---------- ۶) سبد → تبدیل‌شده
    if cart is not None:
        cart_service.mark_converted(db, cart, order.id)

    notification_service.notify(
        db, buyer.id, type="order.created", title="سفارش ثبت شد",
        body=f"سفارش {order.order_number} ثبت شد؛ تا پرداخت {get_settings().payment_deadline_minutes} دقیقه فرصت دارید.",
        market_id=market.id, payload={"order_id": order.id},
    )
    seller_user_ids = [db.get(SellerProfile, pid).user_id for pid in offers_by_seller]
    notification_service.notify(
        db, seller_user_ids, type="order.new", title="سفارش جدید",
        body="یک سفارش جدید برای شما ثبت شد؛ پس از پرداخت خریدار برای پذیرش آماده است.",
        market_id=market.id, payload={"order_id": order.id},
    )
    audit_service.log_action(db, action="order.create", market_id=market.id, actor=buyer,
                             entity_type="order", entity_id=order.id,
                             after={"total_rials": order.total_rials,
                                    "sellers": len(offers_by_seller)})
    return order


def ordered_sellers(offers_by_seller: dict):
    """ترتیب پایدار فروشنده‌ها برای شماره‌گذاری زیرسفارش."""
    for pid in sorted(offers_by_seller.keys()):
        yield pid, offers_by_seller[pid]
