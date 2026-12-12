"""Serializerهای پاسخ — قرارداد JSON یکسان با فرانت‌اند.

قواعد حریم خصوصی:
- شماره تماس و مشخصات ساکنان برای سایر اعضا عمومی نیست (ماسک می‌شود).
- اطلاعات تماس خریدار فقط پس از پرداخت و برای انجام تحویل نمایش داده می‌شود.
- کد تحویل فقط برای خریدار و فقط وقتی سفارش آمادهٔ تحویل است نمایش داده می‌شود.
- اطلاعات تسویهٔ فروشنده هرگز در پاسخ‌های عمومی نیست.
"""
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (ApprovalRequest, Category, Delivery, DeliveryStatus, Dispute, Market,
                        MarketRules, Membership, Notification, Offer, OfferStatus, Order, OrderItem,
                        Payment, ProductReview, SellerOrder, SellerProfile, SellerPermission,
                        Settlement, Unit, User)
from app.models.fulfillment import (FulfillmentGroup, FulfillmentItem, FulfillmentNode)
from app.services import inventory_service
from app.services.fulfillment_service import delivery_options as _offer_delivery_options


def iso(dt) -> str | None:
    return dt.isoformat() if dt else None


def mask_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    return f"{phone[:4]}****{phone[-4:]}"


def serialize_user(user: User, *, own: bool = False) -> dict:
    return {
        "id": user.id,
        "phone": user.phone if own else mask_phone(user.phone),
        "full_name": user.full_name,
        "is_super_admin": user.is_super_admin,
    }


def serialize_market(market: Market) -> dict:
    rules = market.rules
    return {
        "id": market.id,
        "code": market.code,
        "name": market.name,
        "address": market.address,
        "is_active": market.is_active,
        "rules": serialize_rules(rules) if rules else None,
    }


def serialize_rules(rules: MarketRules) -> dict:
    return {
        "commission_percent": rules.commission_percent,
        "payment_deadline_minutes": rules.payment_deadline_minutes,
        "allow_reviews": rules.allow_reviews,
        "allow_supply_chain": rules.allow_supply_chain,
        "offer_edit_requires_reapproval": rules.offer_edit_requires_reapproval,
        "delivery_methods": rules.delivery_methods,
        "currency": rules.currency,
    }


def serialize_category(cat: Category) -> dict:
    return {"id": cat.id, "name": cat.name, "is_allowed": cat.is_allowed,
            "parent_id": cat.parent_id, "sort": cat.sort}


def serialize_membership(db: Session, m: Membership) -> dict:
    market = db.get(Market, m.market_id)
    unit = db.get(Unit, m.unit_id) if m.unit_id else None
    return {
        "id": m.id, "market_id": m.market_id, "market_name": market.name if market else None,
        "market_code": market.code if market else None,
        "status": m.status, "unit_number": unit.unit_number if unit else None,
        "full_name": m.full_name, "alias": m.alias, "requested_at": iso(m.requested_at),
        "decided_at": iso(m.decided_at), "note": m.note,
    }


def serialize_seller_public(db: Session, profile: SellerProfile) -> dict:
    perm_cats = db.query(Category).join(SellerPermission, SellerPermission.category_id == Category.id) \
        .filter(SellerPermission.seller_profile_id == profile.id).all()
    return {
        "id": profile.id,
        "display_name": profile.display_name,
        "description": profile.description,
        "working_hours": profile.working_hours,
        "categories": [c.name for c in perm_cats],
    }


def serialize_offer(db: Session, offer: Offer) -> dict:
    product = offer.product
    profile = db.get(SellerProfile, offer.seller_profile_id)
    available = inventory_service.available_qty(db, offer)
    variant_label = offer.variant.label if offer.variant else None
    return {
        "id": offer.id,
        "market_id": offer.market_id,
        "product_id": product.id,
        "title": product.title,
        "brand": product.brand,
        "unit_label": product.unit_label,
        "images": product.images or [],
        "variant_id": offer.variant_id,
        "variant_label": variant_label,
        "description": product.description,
        "price_rials": offer.price_rials,
        "compare_at_price_rials": offer.compare_at_price_rials,
        "min_order_qty": offer.min_order_qty,
        "max_order_qty": offer.max_order_qty,
        "supply_source": offer.supply_source,
        "available_qty": available,
        "prep_hours": offer.prep_hours,
        "delivery_methods": offer.delivery_methods,
        "delivery_fee_rials": offer.delivery_fee_rials,
        "free_delivery_over_rials": offer.free_delivery_over_rials,
        # مقایسهٔ واقعی قیمت (v1.15): مقدار عددی واحد + قیمت هر واحد + آخرین به‌روزرسانی
        "unit_qty": offer.unit_qty,
        "unit_price_rials": (round(offer.price_rials / offer.unit_qty)
                             if offer.unit_qty and offer.unit_qty > 0 else None),
        "updated_at": iso(offer.updated_at) if getattr(offer, "updated_at", None) else None,
        "storage_conditions": offer.storage_conditions,
        "expiry_note": offer.expiry_note,
        "status": offer.status,
        "category_id": product.category_id,
        "seller": {"id": profile.id, "display_name": profile.display_name} if profile else None,
        "seller_rating": seller_rating_stats(db, profile.id if profile else None),
        # گزینه‌های «دریافت از فروشگاه برج» — فروشنده/اجراکننده/هزینه پیش از پرداخت (v1.13)
        "node_delivery_options": _offer_delivery_options(db, offer),
        "published_at": iso(offer.published_at),
    }


def seller_rating_stats(db: Session, seller_profile_id: int | None) -> dict | None:
    """میانگین ستاره و تعداد نظرهای ثبت‌شده برای یک فروشنده (روی همهٔ عرضه‌هایش)."""
    if seller_profile_id is None:
        return None
    rows = (
        db.query(func.count(ProductReview.id), func.avg(ProductReview.rating))
        .join(Offer, Offer.id == ProductReview.offer_id)
        .filter(Offer.seller_profile_id == seller_profile_id)
        .first()
    )
    count, avg = rows or (0, None)
    if not count:
        return None
    return {"avg": round(float(avg), 1), "count": int(count)}


def serialize_reviews(db: Session, reviews: list[ProductReview]) -> list[dict]:
    """فهرست نظرها با نام نمایشی خریدار — اولویت با اسم مستعار (v1.12)."""
    from app.services import membership_service
    return [
        {
            "id": r.id, "rating": r.rating, "text": r.text,
            "offer_id": r.offer_id, "product_id": r.product_id,
            "buyer_name": membership_service.display_name(db, getattr(r, "market_id", None), r.buyer_id),
            "created_at": iso(r.created_at),
        }
        for r in reviews
    ]


def serialize_order_item(item: OrderItem) -> dict:
    return {
        "id": item.id, "offer_id": item.offer_id, "title": item.title,
        "variant_label": item.variant_label, "unit_label": item.unit_label,
        "image_url": item.image_url, "qty": item.qty,
        "unit_price_rials": item.unit_price_rials,
        "total_price_rials": item.total_price_rials,
        "supply_source": item.supply_source, "supply_status": item.supply_status,
        "supply_external_ref": item.supply_external_ref,
    }


def serialize_delivery(db: Session, delivery: Delivery, *, viewer: str) -> dict:
    """viewer: buyer | seller | admin — نمایش تماس/کد طبق نیاز عملیاتی."""
    sub = db.get(SellerOrder, delivery.seller_order_id)
    order = db.get(Order, sub.order_id) if sub else None
    show_contact = viewer == "buyer" or (order is not None and order.paid_at is not None)
    show_code = viewer == "buyer" and sub is not None and sub.status == "ready" \
        and delivery.delivery_code is not None
    return {
        "id": delivery.id,
        "seller_order_id": delivery.seller_order_id,
        "method": delivery.method,
        "status": delivery.status,
        "address_text": delivery.address_text if show_contact else None,
        "unit_number": delivery.unit_number if show_contact else None,
        "contact_name": delivery.contact_name if show_contact else None,
        "contact_phone": delivery.contact_phone if show_contact else None,
        "slot": delivery.slot,
        "delivery_code": delivery.delivery_code if show_code else None,
        "attempts": delivery.attempts,
        "picked_at": iso(delivery.picked_at),
        "delivered_at": iso(delivery.delivered_at),
        "fail_reason": delivery.fail_reason,
    }


def serialize_fulfillment_group(db: Session, group, *, viewer: str = "buyer") -> dict:
    from app.services import fulfillment_service
    node = db.get(FulfillmentNode, group.node_id) if group.node_id else None
    items = db.query(OrderItem).join(FulfillmentItem, FulfillmentItem.order_item_id == OrderItem.id) \
        .filter(FulfillmentItem.group_id == group.id).all()
    show_code = viewer == "buyer" and group.status == "ready" and group.pickup_code is not None
    return {
        "id": group.id,
        "seller_order_id": group.seller_order_id,
        "service": group.service,
        "seq": group.seq,
        "status": group.status,
        "node": {"id": node.id, "name": node.name, "location_text": node.location_text,
                 "open_hours": node.open_hours,
                 # خریدار برای تصمیم «تحویل مستقیم یا بازپرداخت» باید فعال‌بودن گره را بداند (v1.15)
                 "is_active": node.is_active} if node else None,
        # بازهٔ دریافت انتخابی خریدار — وعدهٔ قابل‌فهم به‌جای موعد خشک (v1.15)
        "window": fulfillment_service.serialize_group_window(db, group),
        "items": [{"order_item_id": i.id, "title": i.title, "qty": i.qty,
                   "total_price_rials": i.total_price_rials} for i in items],
        "fee_rials": group.fee_rials,
        "fee_payer": group.fee_payer,
        "pickup_code": group.pickup_code if show_code else None,
        "due_at": iso(group.due_at),
        "ready_at": iso(group.ready_at),
        "delivered_at": iso(group.delivered_at),
        "cancel_reason": group.cancel_reason,
        "created_at": iso(group.created_at),
    }


def serialize_seller_order(db: Session, sub: SellerOrder, *, viewer: str = "seller") -> dict:
    profile = db.get(SellerProfile, sub.seller_profile_id)
    order = db.get(Order, sub.order_id)
    items = db.query(OrderItem).filter(OrderItem.seller_order_id == sub.id).all()
    delivery = db.query(Delivery).filter(Delivery.seller_order_id == sub.id).first()
    has_review = db.query(ProductReview).filter(ProductReview.seller_order_id == sub.id).first() is not None
    groups = db.query(FulfillmentGroup).filter(
        FulfillmentGroup.seller_order_id == sub.id).order_by(FulfillmentGroup.seq).all()
    return {
        "id": sub.id,
        "order_id": sub.order_id,
        "has_review": has_review,
        "order_number": order.order_number if order else None,
        "market_id": sub.market_id,
        "buyer_id": order.buyer_id if order else None,
        "sub_number": sub.sub_number,
        "status": sub.status,
        "items_total_rials": sub.items_total_rials,
        "delivery_fee_rials": sub.delivery_fee_rials,
        "total_rials": sub.total_rials,
        "buyer_note": sub.buyer_note,
        "seller": {"id": profile.id, "display_name": profile.display_name} if profile else None,
        "items": [serialize_order_item(i) for i in items],
        "delivery": serialize_delivery(db, delivery, viewer=viewer) if delivery else None,
        "groups": [serialize_fulfillment_group(db, g, viewer=viewer) for g in groups],
        "accepted_at": iso(sub.accepted_at),
        "ready_at": iso(sub.ready_at),
        "delivered_at": iso(sub.delivered_at),
        "closed_at": iso(sub.closed_at),
        "close_reason": sub.close_reason,
        "created_at": iso(sub.created_at),
    }


def serialize_order(db: Session, order: Order, *, viewer: str = "buyer") -> dict:
    from app.services import membership_service
    subs = db.query(SellerOrder).filter(SellerOrder.order_id == order.id).order_by(SellerOrder.id).all()
    payment = db.query(Payment).filter(Payment.order_id == order.id) \
        .order_by(Payment.id.desc()).first()
    return {
        "id": order.id,
        "market_id": order.market_id,
        "order_number": order.order_number,
        "status": order.status,
        "subtotal_rials": order.subtotal_rials,
        "delivery_total_rials": order.delivery_total_rials,
        "node_fee_total_rials": order.node_fee_total_rials,
        "total_rials": order.total_rials,
        "currency": order.currency,
        "buyer_note": order.buyer_note,
        "buyer_display": membership_service.display_name(db, order.market_id, order.buyer_id),
        "buyer": serialize_user(db.get(User, order.buyer_id)) if viewer in ("seller", "admin") else None,
        "payment": {
            "id": payment.id, "status": payment.status, "amount_rials": payment.amount_rials,
            "provider": payment.provider, "expires_at": iso(payment.expires_at),
        } if payment else None,
        "seller_orders": [serialize_seller_order(db, s, viewer=viewer) for s in subs],
        "paid_at": iso(order.paid_at),
        "cancelled_at": iso(order.cancelled_at),
        "expired_at": iso(order.expired_at),
        "completed_at": iso(order.completed_at),
        "created_at": iso(order.created_at),
    }


def serialize_payment(p: Payment) -> dict:
    return {
        "id": p.id, "order_id": p.order_id, "provider": p.provider,
        "provider_ref": p.provider_ref, "amount_rials": p.amount_rials,
        "status": p.status, "paid_at": iso(p.paid_at), "expires_at": iso(p.expires_at),
        "callback_count": p.callback_count,
    }


def serialize_approval(db: Session, a: ApprovalRequest) -> dict:
    offer = db.get(Offer, a.offer_id) if a.offer_id else None
    profile = db.get(SellerProfile, a.seller_profile_id) if a.seller_profile_id else None
    return {
        "id": a.id, "market_id": a.market_id, "type": a.type, "status": a.status,
        "payload": a.payload,
        "offer": serialize_offer(db, offer) if offer else None,
        "seller": ({"id": profile.id, "display_name": profile.display_name,
                    "user": serialize_user(db.get(User, profile.user_id)),
                    "proposed_categories": profile.proposed_categories,
                    "description": profile.description,
                    "supply_methods": profile.supply_methods,
                    "delivery_methods": profile.delivery_methods,
                    "working_hours": profile.working_hours} if profile else None),
        "requested_at": iso(a.created_at),
        "decided_at": iso(a.decided_at),
        "note": a.note,
    }


def serialize_notification(n: Notification) -> dict:
    return {"id": n.id, "type": n.type, "title": n.title, "body": n.body,
            "payload": n.payload, "market_id": n.market_id,
            "read": n.read_at is not None, "created_at": iso(n.created_at)}


def serialize_dispute(db: Session, d: Dispute) -> dict:
    profile = db.get(SellerProfile, d.against_seller_profile_id) if d.against_seller_profile_id else None
    return {
        "id": d.id, "order_id": d.order_id, "seller_order_id": d.seller_order_id,
        "title": d.title, "description": d.description, "status": d.status,
        "resolution": d.resolution,
        "against_seller": {"id": profile.id, "display_name": profile.display_name} if profile else None,
        "resolved_at": iso(d.resolved_at), "created_at": iso(d.created_at),
    }


def serialize_settlement(s: Settlement) -> dict:
    return {
        "id": s.id, "seller_order_id": s.seller_order_id, "market_id": s.market_id,
        "gross_rials": s.gross_rials, "commission_rials": s.commission_rials,
        "net_rials": s.net_rials, "status": s.status, "period_label": s.period_label,
        "settled_at": iso(s.settled_at), "created_at": iso(s.created_at),
    }


def serialize_review(db: Session, r: ProductReview) -> dict:
    return serialize_reviews(db, [r])[0]
