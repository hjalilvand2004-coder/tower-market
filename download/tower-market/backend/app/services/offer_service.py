"""عرضهٔ فروشنده: ساخت، ویرایش، ارسال برای تأیید، تغییرات پس از تأیید و نسخه‌ها.

قواعد سند:
- تأیید مدیریت = مجوز عرضه در بازار (نه تضمین کیفیت).
- تغییرهای «کلی» (ماهیت محصول/دسته/منبع تأمین) همیشه نیازمند تأیید مجدد است.
- تغییر در حال بررسی، بی‌اجازه جایگزین نسخهٔ فعال نمی‌شود (pending_changes).
- نسخهٔ تأییدشده + تاریخچهٔ تغییرات نگه داشته می‌شود (offer_versions).
"""
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, ValidationError
from app.core.security import now_utc
from app.models import (ApprovalRequest, ApprovalStatus, ApprovalType, Category, DeliveryMethod,
                        MarketRules, Offer, OfferStatus, OfferVersion, Product, ProductVariant,
                        SellerProfile, SupplySource)
from app.services import audit_service, catalog_service, inventory_service, notification_service

MINOR_FIELDS = {"price_rials", "compare_at_price_rials", "delivery_fee_rials",
                "free_delivery_over_rials", "prep_hours", "storage_conditions", "expiry_note", "note",
                "unit_qty"}
MAJOR_FIELDS = {"product_id", "variant_id", "min_order_qty", "max_order_qty",
                "supply_source", "delivery_methods"}


def snapshot_payload(db: Session, offer: Offer) -> dict:
    product = db.get(Product, offer.product_id)
    variant = db.get(ProductVariant, offer.variant_id) if offer.variant_id else None
    return {
        "product_title": product.title if product else None,
        "brand": product.brand if product else None,
        "unit_label": product.unit_label if product else None,
        "images": (product.images or []) if product else [],
        "variant_label": variant.label if variant else None,
        "category_id": product.category_id if product else None,
        "price_rials": offer.price_rials,
        "compare_at_price_rials": offer.compare_at_price_rials,
        "min_order_qty": offer.min_order_qty,
        "max_order_qty": offer.max_order_qty,
        "supply_source": offer.supply_source,
        "prep_hours": offer.prep_hours,
        "delivery_methods": offer.delivery_methods,
        "delivery_fee_rials": offer.delivery_fee_rials,
        "free_delivery_over_rials": offer.free_delivery_over_rials,
        "storage_conditions": offer.storage_conditions,
        "expiry_note": offer.expiry_note,
    }


def create_offer(db: Session, market_id: int, profile: SellerProfile, *, data: dict) -> Offer:
    product = db.get(Product, data.get("product_id") or 0)
    if product is None or product.market_id != market_id:
        raise NotFound("محصول یافت نشد")
    if not product.is_active:
        raise ValidationError("محصول غیرفعال است")

    offer = Offer(
        market_id=market_id,
        seller_profile_id=profile.id,
        product_id=product.id,
        variant_id=data.get("variant_id"),
        status=OfferStatus.draft,
        price_rials=int(data.get("price_rials") or 0),
        compare_at_price_rials=data.get("compare_at_price_rials"),
        min_order_qty=int(data.get("min_order_qty") or 1),
        max_order_qty=data.get("max_order_qty"),
        supply_source=data.get("supply_source") or SupplySource.seller_own,
        prep_hours=int(data.get("prep_hours") or 24),
        delivery_methods=data.get("delivery_methods") or ["door"],
        delivery_fee_rials=int(data.get("delivery_fee_rials") or 0),
        free_delivery_over_rials=data.get("free_delivery_over_rials"),
        unit_qty=data.get("unit_qty"),
        storage_conditions=data.get("storage_conditions"),
        expiry_note=data.get("expiry_note"),
        note=data.get("note"),
    )
    if offer.price_rials <= 0:
        raise ValidationError("قیمت باید مثبت باشد (واحد: ریال)")
    db.add(offer)
    db.flush()
    if offer.supply_source == SupplySource.seller_own:
        inventory_service.ensure_balance(db, offer, initial=int(data.get("initial_stock") or 0))
    audit_service.log_action(db, action="offer.create", market_id=market_id,
                             entity_type="offer", entity_id=offer.id, after={"status": "draft"})
    return offer


def update_offer(db: Session, offer: Offer, rules: MarketRules, *, data: dict) -> Offer:
    """ویرایش عرضه — پیش‌نویس آزاد؛ پس از تأیید طبق سیاست بازار."""
    if offer.status == OfferStatus.draft:
        for f in (MINOR_FIELDS | MAJOR_FIELDS):
            if f in data:
                setattr(offer, f, data[f])
        if offer.price_rials <= 0:
            raise ValidationError("قیمت باید مثبت باشد")
        db.flush()
        return offer

    if offer.status not in (OfferStatus.active, OfferStatus.approved, OfferStatus.paused):
        raise Conflict("عرضه در وضعیت فعلی قابل ویرایش نیست")

    changes: dict = {}
    for f in MAJOR_FIELDS:
        if f in data:
            changes[f] = data[f]
    for f in MINOR_FIELDS:
        if f in data:
            if rules.offer_edit_requires_reapproval:
                changes[f] = data[f]
            else:
                before = getattr(offer, f)
                setattr(offer, f, data[f])
                if f == "price_rials" and before != data[f]:
                    audit_service.log_action(
                        db, action="offer.price_change", market_id=offer.market_id,
                        entity_type="offer", entity_id=offer.id,
                        before={"price_rials": before}, after={"price_rials": data[f]},
                    )
    if not changes:
        db.flush()
        return offer

    # تغییر در حال بررسی — بی‌اجازه جایگزین نسخهٔ فعال نمی‌شود
    offer.pending_changes = {**(offer.pending_changes or {}), **changes}
    pending = db.query(ApprovalRequest).filter(
        ApprovalRequest.offer_id == offer.id,
        ApprovalRequest.type == ApprovalType.offer_change,
        ApprovalRequest.status == ApprovalStatus.pending,
    ).first()
    if pending is None:
        db.add(ApprovalRequest(
            market_id=offer.market_id,
            type=ApprovalType.offer_change,
            seller_profile_id=offer.seller_profile_id,
            offer_id=offer.id,
            payload=offer.pending_changes,
            requested_by_id=offer.seller_profile_id,
        ))
    db.flush()
    notification_service.notify_market_admins(
        db, offer.market_id, type="offer.change_requested", title="درخواست تغییر عرضه",
        body="فروشنده‌ای تغییراتی برای عرضهٔ فعال ثبت کرد.",
        payload={"offer_id": offer.id},
    )
    return offer


def set_stock(db: Session, offer: Offer, on_hand: int) -> None:
    inventory_service.set_stock(db, offer, on_hand)
    audit_service.log_action(db, action="offer.stock_change", market_id=offer.market_id,
                             entity_type="offer", entity_id=offer.id,
                             after={"on_hand": on_hand})


def submit_for_review(db: Session, offer: Offer, profile: SellerProfile) -> Offer:
    if offer.status not in (OfferStatus.draft, OfferStatus.rejected):
        raise Conflict("این عرضه قبلاً ارسال شده است")

    product = db.get(Product, offer.product_id)
    if product is None or not product.is_active:
        raise ValidationError("محصول نامعتبر یا غیرفعال است")
    if product.category_id is None:
        raise ValidationError("محصول بدون دسته است")
    cat = db.get(Category, product.category_id)
    if cat is None or cat.market_id != offer.market_id or not cat.is_allowed:
        raise ValidationError("دستهٔ محصول در این بازار مجاز نیست")
    if not catalog_service.seller_can_sell_category(db, profile.id, product.category_id):
        raise ValidationError("شما مجوز فروش در دستهٔ این محصول را ندارید")
    if offer.price_rials <= 0:
        raise ValidationError("قیمت باید مثبت باشد")
    if offer.max_order_qty and offer.min_order_qty > offer.max_order_qty:
        raise ValidationError("حداقل خرید نمی‌تواند بیشتر از حداکثر باشد")

    offer.status = OfferStatus.pending_review
    db.add(ApprovalRequest(
        market_id=offer.market_id,
        type=ApprovalType.offer,
        seller_profile_id=profile.id,
        offer_id=offer.id,
        payload=snapshot_payload(db, offer),
        requested_by_id=profile.user_id,
    ))
    db.flush()
    notification_service.notify_market_admins(
        db, offer.market_id, type="offer.submitted", title="عرضهٔ جدید برای تأیید",
        body=f"«{product.title}» برای تأیید ارسال شد.",
        payload={"offer_id": offer.id},
    )
    audit_service.log_action(db, action="offer.submit", market_id=offer.market_id,
                             entity_type="offer", entity_id=offer.id,
                             after={"status": "pending_review"})
    return offer


def approve_offer(db: Session, approval: ApprovalRequest, admin_id: int,
                  note: str | None = None) -> Offer:
    offer = db.get(Offer, approval.offer_id)
    if offer is None:
        raise NotFound("عرضه یافت نشد")

    # کنترل قابلیت انتشار + گیت داوری — تأیید مدیر جایگزین الزام ایمنی یا تصمیم هیئت نیست (v1.16)
    from app.services import feature_service, review_service
    product = db.get(Product, offer.product_id)
    feature_service.assert_op_allowed(db, offer.market_id, "retail.publish_offer",
                                      role="market_admin",
                                      category_id=product.category_id if product else None)
    review_service.publish_gate(db, offer)

    if approval.type == ApprovalType.offer:
        if offer.status != OfferStatus.pending_review:
            raise Conflict("این عرضه در وضعیت بررسی نیست")
        _publish_version(db, offer, approved_by=admin_id)
        offer.status = OfferStatus.active
        offer.published_at = now_utc()
        notification_service.notify(
            db, offer.seller_profile_id and db.get(SellerProfile, offer.seller_profile_id).user_id,
            type="offer.approved", title="تأیید عرضه",
            body="عرضهٔ شما تأیید و در فروشگاه بازار فعال شد.",
            market_id=offer.market_id,
        )
    else:  # offer_change
        if offer.pending_changes is None:
            raise Conflict("تغییر در حال بررسی وجود ندارد")
        for f, v in offer.pending_changes.items():
            setattr(offer, f, v)
        offer.pending_changes = None
        _publish_version(db, offer, approved_by=admin_id)
        notification_service.notify(
            db, db.get(SellerProfile, offer.seller_profile_id).user_id,
            type="offer.change_approved", title="تأیید تغییرات عرضه",
            body="تغییرات عرضهٔ شما تأیید و اعمال شد.",
            market_id=offer.market_id,
        )

    approval.status = ApprovalStatus.approved
    approval.decided_by_id = admin_id
    approval.decided_at = now_utc()
    approval.note = note
    audit_service.log_action(db, action=f"approval.{approval.type}.approve",
                             market_id=offer.market_id, actor_role="market_admin",
                             entity_type="offer", entity_id=offer.id,
                             after={"status": offer.status})
    return offer


def reject_approval(db: Session, approval: ApprovalRequest, admin_id: int,
                    note: str | None = None) -> None:
    approval.status = ApprovalStatus.rejected
    approval.decided_by_id = admin_id
    approval.decided_at = now_utc()
    approval.note = note
    if approval.type == ApprovalType.offer:
        offer = db.get(Offer, approval.offer_id)
        if offer and offer.status == OfferStatus.pending_review:
            offer.status = OfferStatus.rejected
            offer.note = note
        if offer:
            notification_service.notify(
                db, db.get(SellerProfile, offer.seller_profile_id).user_id,
                type="offer.rejected", title="رد عرضه",
                body=note or "عرضهٔ شما تأیید نشد.", market_id=offer.market_id,
            )
    else:
        offer = db.get(Offer, approval.offer_id)
        if offer:
            offer.pending_changes = None
            notification_service.notify(
                db, db.get(SellerProfile, offer.seller_profile_id).user_id,
                type="offer.change_rejected", title="رد تغییرات عرضه",
                body=note or "تغییرات پیشنهادی شما تأیید نشد.", market_id=offer.market_id,
            )
    audit_service.log_action(db, action=f"approval.{approval.type}.reject",
                             market_id=approval.market_id, actor_role="market_admin",
                             entity_type="offer", entity_id=approval.offer_id, after={"note": note})


def _publish_version(db: Session, offer: Offer, approved_by: int) -> OfferVersion:
    last = db.query(OfferVersion).filter(OfferVersion.offer_id == offer.id) \
        .order_by(OfferVersion.version_no.desc()).first()
    db.query(OfferVersion).filter(
        OfferVersion.offer_id == offer.id, OfferVersion.is_active == True,  # noqa: E712
    ).update({"is_active": False})
    version = OfferVersion(
        offer_id=offer.id,
        version_no=(last.version_no + 1) if last else 1,
        payload=snapshot_payload(db, offer),
        approved_by_id=approved_by,
        approved_at=now_utc(),
        is_active=True,
    )
    db.add(version)
    db.flush()
    offer.active_version_id = version.id
    return version


def set_seller_offer_status(db: Session, offer: Offer, *, new_status: OfferStatus) -> Offer:
    allowed = {
        OfferStatus.paused: {OfferStatus.active},
        OfferStatus.active: {OfferStatus.paused},
        OfferStatus.ended: {OfferStatus.active, OfferStatus.paused},
    }
    if new_status not in allowed or offer.status not in allowed[new_status]:
        raise Conflict("این تغییر وضعیت برای عرضه مجاز نیست")
    offer.status = new_status
    db.flush()
    audit_service.log_action(db, action=f"offer.{new_status}", market_id=offer.market_id,
                             entity_type="offer", entity_id=offer.id,
                             after={"status": new_status})
    return offer


def validate_delivery_methods(offer: Offer, rules: MarketRules) -> None:
    for m in offer.delivery_methods:
        if m not in [dm.value for dm in DeliveryMethod]:
            raise ValidationError(f"روش تحویل نامعتبر: {m}")
