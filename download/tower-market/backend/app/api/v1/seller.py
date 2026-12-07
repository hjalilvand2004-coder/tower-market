"""پنل فروشنده: درخواست فروشندگی، محصولات، عرضه‌ها، سفارش‌های دریافتی و تسویه."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, PageParams, require_seller
from app.core.errors import Conflict, NotFound, PermissionDenied
from app.models import (MarketRules, Offer, OfferStatus, SellerOrder, SellerProfile,
                        Settlement, User)
from app.services import (catalog_service, membership_service, offer_service, order_service,
                          settlement_service)
from app.api.v1.serializers import (serialize_offer, serialize_order, serialize_seller_order,
                                    serialize_settlement)

router = APIRouter(tags=["seller"])


class SellerApplicationIn(BaseModel):
    display_name: str
    description: str | None = None
    proposed_categories: list[str]
    supply_methods: list[str] | None = None
    delivery_methods: list[str] | None = None
    working_hours: dict | None = None
    settlement_info: dict | None = None


@router.post("/markets/{market_id}/seller-applications")
def apply(market_id: int, payload: SellerApplicationIn,
          db: Session = Depends(get_db), user: CurrentUser = None):
    profile = seller_service_submit(db, market_id, user.id, payload.model_dump())
    db.commit()
    return {"id": profile.id, "status": profile.status}


def seller_service_submit(db: Session, market_id: int, user_id: int, data: dict):
    from app.services import seller_service
    return seller_service.submit_application(db, market_id, user_id, data=data)


@router.get("/markets/{market_id}/seller/profile")
def my_seller_profile(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    profile = db.query(SellerProfile).filter(
        SellerProfile.market_id == market_id, SellerProfile.user_id == user.id).first()
    if profile is None:
        return {"profile": None}
    return {
        "profile": {
            "id": profile.id, "display_name": profile.display_name,
            "description": profile.description, "status": profile.status,
            "submitted_at": profile.submitted_at.isoformat() if profile.submitted_at else None,
            "note": profile.note,
            "proposed_categories": profile.proposed_categories,
            "working_hours": profile.working_hours,
        },
    }


@router.post("/markets/{market_id}/seller/products")
def create_product(market_id: int, payload: dict,
                   db: Session = Depends(get_db), user: CurrentUser = None,
                   profile: SellerProfile = Depends(require_seller)):
    from app.services import membership_service
    market = membership_service.get_market_or_404(db, market_id)
    product = catalog_service.create_product(db, market, user, data=payload)
    db.commit()
    return {"id": product.id, "title": product.title}


@router.post("/markets/{market_id}/seller/products/import")
def import_product(market_id: int, payload: dict,
                   db: Session = Depends(get_db), user: CurrentUser = None,
                   profile: SellerProfile = Depends(require_seller)):
    from app.services import membership_service
    market = membership_service.get_market_or_404(db, market_id)
    product = catalog_service.import_product_from_supply_chain(
        db, market, user, external_product_id=payload.get("external_product_id") or "")
    db.commit()
    return {"id": product.id, "title": product.title,
            "source": product.source, "external_product_id": product.external_product_id}


@router.get("/markets/{market_id}/seller/products")
def my_products(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                profile: SellerProfile = Depends(require_seller)):
    from app.models import Product
    rows = db.query(Product).filter(Product.market_id == market_id,
                                    Product.created_by_id == user.id) \
        .order_by(Product.id.desc()).limit(100).all()
    return {"items": [{"id": p.id, "title": p.title, "brand": p.brand,
                       "unit_label": p.unit_label, "source": p.source,
                       "external_product_id": p.external_product_id,
                       "category_id": p.category_id, "images": p.images or []} for p in rows]}


class OfferIn(BaseModel):
    product_id: int
    variant_id: int | None = None
    price_rials: int = Field(gt=0)
    compare_at_price_rials: int | None = None
    min_order_qty: int = Field(default=1, ge=1)
    max_order_qty: int | None = None
    supply_source: str = "seller_own"
    initial_stock: int = 0
    prep_hours: int = 24
    delivery_methods: list[str] = ["door"]
    delivery_fee_rials: int = 0
    free_delivery_over_rials: int | None = None
    storage_conditions: str | None = None
    expiry_note: str | None = None
    note: str | None = None


@router.post("/markets/{market_id}/seller/offers")
def create_offer(market_id: int, payload: OfferIn,
                 db: Session = Depends(get_db), user: CurrentUser = None,
                 profile: SellerProfile = Depends(require_seller)):
    rules = db.get(MarketRules, market_id)
    offer = offer_service.create_offer(db, market_id, profile, data=payload.model_dump())
    offer_service.validate_delivery_methods(offer, rules)
    db.commit()
    return serialize_offer(db, offer)


@router.get("/markets/{market_id}/seller/offers")
def my_offers(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
              profile: SellerProfile = Depends(require_seller),
              page: PageParams = None, status: str | None = None):
    q = db.query(Offer).filter(Offer.market_id == market_id,
                               Offer.seller_profile_id == profile.id)
    if status:
        q = q.filter(Offer.status == status)
    total = q.count()
    rows = q.order_by(Offer.id.desc()).offset(page.offset).limit(page.page_size).all()
    return {"items": [serialize_offer(db, o) for o in rows],
            "total": total, "page": page.page, "page_size": page.page_size}


@router.patch("/markets/{market_id}/seller/offers/{offer_id}")
def update_offer(market_id: int, offer_id: int, payload: dict,
                 db: Session = Depends(get_db), user: CurrentUser = None,
                 profile: SellerProfile = Depends(require_seller)):
    offer = _own_offer(db, offer_id, profile)
    rules = db.get(MarketRules, market_id)
    if rules is None:
        rules = MarketRules(market_id=market_id)
    offer_service.update_offer(db, offer, rules, data=payload)
    if "on_hand" in payload:
        offer_service.set_stock(db, offer, int(payload["on_hand"]))
    db.commit()
    return serialize_offer(db, offer)


@router.post("/markets/{market_id}/seller/offers/{offer_id}/submit")
def submit_offer(market_id: int, offer_id: int, db: Session = Depends(get_db),
                 user: CurrentUser = None, profile: SellerProfile = Depends(require_seller)):
    offer = _own_offer(db, offer_id, profile)
    offer_service.submit_for_review(db, offer, profile)
    db.commit()
    return serialize_offer(db, offer)


@router.post("/markets/{market_id}/seller/offers/{offer_id}/stock")
def set_stock(market_id: int, offer_id: int, payload: dict,
              db: Session = Depends(get_db), user: CurrentUser = None,
              profile: SellerProfile = Depends(require_seller)):
    offer = _own_offer(db, offer_id, profile)
    offer_service.set_stock(db, offer, int(payload.get("on_hand") or 0))
    db.commit()
    return serialize_offer(db, offer)


@router.post("/markets/{market_id}/seller/offers/{offer_id}/{action}")
def offer_action(market_id: int, offer_id: int, action: str,
                 db: Session = Depends(get_db), user: CurrentUser = None,
                 profile: SellerProfile = Depends(require_seller)):
    offer = _own_offer(db, offer_id, profile)
    mapping = {"pause": OfferStatus.paused, "resume": OfferStatus.active,
               "end": OfferStatus.ended}
    if action not in mapping:
        raise NotFound("عملیات نامعتبر است")
    offer_service.set_seller_offer_status(db, offer, new_status=mapping[action])
    db.commit()
    return serialize_offer(db, offer)


def _own_offer(db: Session, offer_id: int, profile: SellerProfile) -> Offer:
    offer = db.query(Offer).filter(Offer.id == offer_id,
                                   Offer.seller_profile_id == profile.id).first()
    if offer is None:
        raise NotFound("عرضه یافت نشد")
    return offer


# ---------------- سفارش‌های دریافتی ----------------
@router.get("/seller/orders")
def seller_orders(db: Session = Depends(get_db), user: CurrentUser = None,
                  page: PageParams = None, status: str | None = None,
                  market_id: int | None = None):
    profile_ids = [p.id for p in db.query(SellerProfile).filter(
        SellerProfile.user_id == user.id).all()]
    q = db.query(SellerOrder).filter(SellerOrder.seller_profile_id.in_(profile_ids))
    if status:
        q = q.filter(SellerOrder.status == status)
    if market_id:
        q = q.filter(SellerOrder.market_id == market_id)
    total = q.count()
    rows = q.order_by(SellerOrder.id.desc()).offset(page.offset).limit(page.page_size).all()
    return {"items": [serialize_seller_order(db, s, viewer="seller") for s in rows],
            "total": total, "page": page.page, "page_size": page.page_size}


def _own_seller_order(db: Session, seller_order_id: int, user: User) -> SellerOrder:
    return order_service.get_seller_order(db, seller_order_id, user, as_seller=True)


@router.post("/seller/orders/{seller_order_id}/accept")
def accept_order(seller_order_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    sub = _own_seller_order(db, seller_order_id, user)
    result = order_service.seller_accept(db, sub, user)
    db.commit()
    data = serialize_seller_order(db, sub, viewer="seller")
    data["warnings"] = result["warnings"]
    return data


@router.post("/seller/orders/{seller_order_id}/reject")
def reject_order(seller_order_id: int, payload: dict,
                 db: Session = Depends(get_db), user: CurrentUser = None):
    sub = _own_seller_order(db, seller_order_id, user)
    order_service.seller_reject(db, sub, user, reason=payload.get("reason"))
    db.commit()
    return serialize_seller_order(db, sub, viewer="seller")


@router.post("/seller/orders/{seller_order_id}/preparing")
def preparing_order(seller_order_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    sub = _own_seller_order(db, seller_order_id, user)
    order_service.seller_mark_preparing(db, sub, user)
    db.commit()
    return serialize_seller_order(db, sub, viewer="seller")


@router.post("/seller/orders/{seller_order_id}/ready")
def ready_order(seller_order_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    sub = _own_seller_order(db, seller_order_id, user)
    order_service.seller_mark_ready(db, sub, user)
    db.commit()
    return serialize_seller_order(db, sub, viewer="seller")


@router.post("/seller/orders/{seller_order_id}/deliver")
def deliver_order(seller_order_id: int, payload: dict,
                  db: Session = Depends(get_db), user: CurrentUser = None):
    sub = _own_seller_order(db, seller_order_id, user)
    order_service.confirm_delivery(db, sub, code=payload.get("code") or "", actor=user)
    db.commit()
    return serialize_seller_order(db, sub, viewer="seller")


@router.post("/seller/orders/{seller_order_id}/delivery-fail")
def delivery_fail(seller_order_id: int, payload: dict,
                  db: Session = Depends(get_db), user: CurrentUser = None):
    sub = _own_seller_order(db, seller_order_id, user)
    order_service.report_delivery_failure(db, sub, user,
                                          reason=payload.get("reason") or "ثبت نشده")
    db.commit()
    return serialize_seller_order(db, sub, viewer="seller")


# ---------------- گزارش و تسویه ----------------
@router.get("/seller/settlements")
def seller_settlements(db: Session = Depends(get_db), user: CurrentUser = None,
                       page: PageParams = None, status: str | None = None):
    profile_ids = [p.id for p in db.query(SellerProfile).filter(
        SellerProfile.user_id == user.id).all()]
    q = db.query(Settlement).filter(Settlement.seller_profile_id.in_(profile_ids))
    if status:
        q = q.filter(Settlement.status == status)
    total = q.count()
    rows = q.order_by(Settlement.id.desc()) \
        .offset(page.offset).limit(page.page_size).all()
    return {"items": [serialize_settlement(s) for s in rows],
            "total": total, "page": page.page, "page_size": page.page_size}


@router.get("/seller/summary")
def seller_summary(db: Session = Depends(get_db), user: CurrentUser = None):
    profiles = db.query(SellerProfile).filter(SellerProfile.user_id == user.id).all()
    out = []
    for p in profiles:
        out.append({"market_id": p.market_id, "display_name": p.display_name,
                    **settlement_service.seller_summary(db, p)})
    return {"items": out}
