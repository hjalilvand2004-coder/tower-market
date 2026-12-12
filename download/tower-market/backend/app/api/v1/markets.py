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


@router.get("/offers/{offer_id}/compare")
def compare_offer(market_id: int, offer_id: int, db: Session = Depends(get_db),
                  membership: Membership = Depends(require_active_member)):
    """مقایسهٔ واقعی قیمت (v1.15) — قیمت استاندارد بر اساس واحد، نه صرفاً قیمت بسته.

    - فقط عرضه‌های هم‌دسته با مقدار عددی واحد (unit_qty) مقایسه می‌شوند.
    - دلایل هر پیشنهاد صریح است: «قیمت واحد کمتر»، «بدون هزینهٔ ارسال»،
      «آمادهٔ دریافت امروز» (بازهٔ دارای ظرفیت در فروشگاه برج).
    - دادهٔ ناکافی → برچسب «مقایسهٔ محدود» به‌جای نتیجه‌گیری گمراه‌کننده.
    """
    from app.core.security import now_utc
    from app.services import fulfillment_service

    subject = db.query(Offer).filter(Offer.id == offer_id, Offer.market_id == market_id).first()
    if subject is None:
        raise NotFound("عرضه یافت نشد")
    product = db.get(Product, subject.product_id)

    rows = db.query(Offer).join(Product, Offer.product_id == Product.id).filter(
        Offer.market_id == market_id,
        Offer.status == OfferStatus.active,
        Product.category_id == product.category_id,
        Product.is_active == True,  # noqa: E712
        Offer.unit_qty.isnot(None),
    ).all()

    def _row(o: Offer) -> dict:
        unit_price = round(o.price_rials / o.unit_qty) if o.unit_qty else None
        reasons: list[str] = []
        if unit_price and subject.unit_qty and \
                unit_price < round(subject.price_rials / subject.unit_qty):
            reasons.append("قیمت واحد کمتر")
        if not o.delivery_fee_rials:
            reasons.append("بدون هزینهٔ ارسال")
        elif o.free_delivery_over_rials:
            reasons.append("ارسال رایگان بالای سقف مشخص")
        windows_today = []
        for opt in fulfillment_service.delivery_options(db, o, items_rials=o.price_rials):
            for w in opt.get("next_windows", [])[:1]:
                windows_today.append({"node_name": opt["name"], **w})
        if windows_today:
            reasons.append("آمادهٔ دریافت در فروشگاه برج")
        return {
            "offer_id": o.id,
            "title": o.product.title,
            "brand": o.product.brand,
            "price_rials": o.price_rials,
            "unit_qty": o.unit_qty,
            "unit_label": o.product.unit_label,
            "unit_price_rials": unit_price,
            "delivery_fee_rials": o.delivery_fee_rials,
            "free_delivery_over_rials": o.free_delivery_over_rials,
            "updated_at": (o.updated_at.isoformat() if getattr(o, "updated_at", None) else None),
            "pickup_windows": windows_today,
            "reasons": reasons,
            "is_subject": o.id == subject.id,
            "seller": (db.get(SellerProfile, o.seller_profile_id).display_name
                       if db.get(SellerProfile, o.seller_profile_id) else None),
        }

    rows_sorted = sorted(rows, key=lambda o: (o.price_rials / (o.unit_qty or 1)))
    items = [_row(o) for o in rows_sorted]
    comparable_count = sum(1 for i in items if i["unit_price_rials"])
    return {
        "subject_offer_id": subject.id,
        "category_id": product.category_id,
        "unit_label": product.unit_label,
        "items": items,
        "comparable_count": comparable_count,
        "limited": comparable_count < 2,
        "limited_note": ("دادهٔ کافی برای مقایسهٔ واقعی نیست؛ قیمت‌ها قابل‌قیاس نیستند."
                         if comparable_count < 2 else None),
        "generated_at": now_utc().isoformat(),
    }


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
