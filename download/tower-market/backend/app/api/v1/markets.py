"""مرور بازار (فقط اعضای فعال): اطلاعات بازار، دسته‌ها، فروشندگان و عرضه‌ها."""
from fastapi import APIRouter, Depends
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import PageParams, require_active_member
from app.core.errors import NotFound
from app.models import (Category, InventoryBalance, Market, Membership, Offer, OfferStatus,
                        Product, ProductReview, SellerProfile, SellerProfileStatus, SupplySource,
                        Unit, User)
from app.api.v1.serializers import (serialize_category, serialize_market, serialize_offer,
                                    serialize_reviews, serialize_seller_public)
from app.services import membership_service

router = APIRouter(prefix="/markets/{market_id}", tags=["market"])


@router.get("")
def get_market(market_id: int, db: Session = Depends(get_db),
               membership: Membership = Depends(require_active_member)):
    market = membership_service.get_market_or_404(db, market_id)
    return {**serialize_market(market), "my_membership": {"id": membership.id,
                                                          "status": membership.status}}


@router.get("/categories")
def list_categories(market_id: int, db: Session = Depends(get_db),
                    membership: Membership = Depends(require_active_member)):
    cats = db.query(Category).filter(Category.market_id == market_id) \
        .order_by(Category.sort).all()
    return {"items": [serialize_category(c) for c in cats]}


@router.get("/sellers")
def list_sellers(market_id: int, db: Session = Depends(get_db),
                 membership: Membership = Depends(require_active_member)):
    profiles = db.query(SellerProfile).filter(
        SellerProfile.market_id == market_id,
        SellerProfile.status == SellerProfileStatus.approved,
    ).order_by(SellerProfile.display_name).all()
    return {"items": [serialize_seller_public(db, p) for p in profiles]}


@router.get("/sellers/{seller_profile_id}")
def get_seller(market_id: int, seller_profile_id: int, db: Session = Depends(get_db),
               membership: Membership = Depends(require_active_member)):
    profile = db.query(SellerProfile).filter(
        SellerProfile.id == seller_profile_id, SellerProfile.market_id == market_id,
        SellerProfile.status == SellerProfileStatus.approved,
    ).first()
    if profile is None:
        raise NotFound("فروشنده یافت نشد")
    offers = db.query(Offer).filter(
        Offer.seller_profile_id == profile.id, Offer.status == OfferStatus.active,
    ).order_by(Offer.id.desc()).limit(50).all()
    return {**serialize_seller_public(db, profile),
            "offers": [serialize_offer(db, o) for o in offers]}


@router.get("/offers")
def list_offers(
    market_id: int,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_active_member),
    q: str | None = None,
    category_id: int | None = None,
    seller_id: int | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    in_stock: bool = False,
    delivery_method: str | None = None,
    sort: str = "newest",
    page: PageParams = None,
):
    query = db.query(Offer).join(Product, Offer.product_id == Product.id).filter(
        Offer.market_id == market_id,
        Offer.status == OfferStatus.active,
        Product.is_active == True,  # noqa: E712
    )
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Product.title.ilike(like), Product.brand.ilike(like)))
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if seller_id:
        query = query.filter(Offer.seller_profile_id == seller_id)
    if min_price is not None:
        query = query.filter(Offer.price_rials >= min_price)
    if max_price is not None:
        query = query.filter(Offer.price_rials <= max_price)
    if delivery_method:
        query = query.filter(Offer.delivery_methods.contains([delivery_method]))
    if in_stock:
        query = query.filter(or_(
            Offer.supply_source == SupplySource.supply_chain,
            db.query(InventoryBalance.id).filter(
                InventoryBalance.offer_id == Offer.id,
                (InventoryBalance.on_hand - InventoryBalance.reserved) > 0,
            ).exists(),
        ))

    order_by = {
        "price_asc": Offer.price_rials.asc(),
        "price_desc": Offer.price_rials.desc(),
    }.get(sort, Offer.id.desc())
    total = query.count()
    rows = query.order_by(order_by).offset(page.offset).limit(page.page_size).all()
    return {"items": [serialize_offer(db, o) for o in rows],
            "total": total, "page": page.page, "page_size": page.page_size}


@router.get("/offers/{offer_id}/reviews")
def list_offer_reviews(market_id: int, offer_id: int, db: Session = Depends(get_db),
                       membership: Membership = Depends(require_active_member)):
    """نظرهای ثبت‌شدهٔ خریداران این عرضه — برای همهٔ اعضای فعال بازار."""
    offer = db.query(Offer).filter(Offer.id == offer_id, Offer.market_id == market_id).first()
    if offer is None:
        raise NotFound("عرضه یافت نشد")
    reviews = (
        db.query(ProductReview)
        .filter(ProductReview.offer_id == offer_id)
        .order_by(ProductReview.id.desc())
        .limit(50)
        .all()
    )
    count, rating_avg = (
        db.query(func.count(ProductReview.id), func.avg(ProductReview.rating))
        .filter(ProductReview.offer_id == offer_id).first()
    ) or (0, None)
    return {
        "items": serialize_reviews(db, reviews),
        "count": int(count),
        "avg_rating": round(float(rating_avg), 1) if rating_avg is not None else None,
    }


@router.get("/offers/{offer_id}")
def get_offer(market_id: int, offer_id: int, db: Session = Depends(get_db),
              membership: Membership = Depends(require_active_member)):
    offer = db.query(Offer).filter(Offer.id == offer_id, Offer.market_id == market_id).first()
    if offer is None:
        raise NotFound("عرضه یافت نشد")
    data = serialize_offer(db, offer)
    if data["status"] != OfferStatus.active and offer.seller_profile_id != _my_seller_id(db, membership):
        # فقط عرضهٔ فعال برای عموم اعضا؛ فروشندهٔ صاحب عرضه وضعیت خودش را می‌بیند
        raise NotFound("این عرضه در فروشگاه عمومی فعال نیست")
    return data


def _my_seller_id(db: Session, membership: Membership) -> int | None:
    profile = db.query(SellerProfile).filter(
        SellerProfile.market_id == membership.market_id,
        SellerProfile.user_id == membership.user_id,
    ).first()
    return profile.id if profile else None
