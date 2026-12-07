"""کاتالوگ: دسته‌ها و محصولات — محصول «مشخصات کالا» است و از عرضهٔ فروشنده جداست."""
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, ValidationError
from app.models import (Category, ExternalCatalogCache, ExternalMapping, Market, Product,
                        ProductSource, SellerPermission, User)


def list_categories(db: Session, market_id: int, *, allowed_only: bool = False) -> list[Category]:
    q = db.query(Category).filter(Category.market_id == market_id)
    if allowed_only:
        q = q.filter(Category.is_allowed == True)  # noqa: E712
    return q.order_by(Category.sort, Category.id).all()


def create_category(db: Session, market: Market, *, name: str, is_allowed: bool = True,
                    parent_id: int | None = None) -> Category:
    name = (name or "").strip()
    if not name:
        raise ValidationError("نام دسته الزامی است")
    exists = db.query(Category).filter(Category.market_id == market.id, Category.name == name).first()
    if exists:
        raise Conflict("این دسته قبلاً تعریف شده است")
    cat = Category(market_id=market.id, name=name, is_allowed=is_allowed, parent_id=parent_id)
    db.add(cat)
    db.flush()
    return cat


def update_category(db: Session, market: Market, category_id: int, *, name: str | None = None,
                    is_allowed: bool | None = None) -> Category:
    cat = db.query(Category).filter(Category.id == category_id, Category.market_id == market.id).first()
    if cat is None:
        raise NotFound("دسته یافت نشد")
    if name is not None:
        cat.name = name.strip()
    if is_allowed is not None:
        cat.is_allowed = is_allowed
    db.flush()
    return cat


def create_product(db: Session, market: Market, user: User, *, data: dict,
                   source: ProductSource = ProductSource.local,
                   external_product_id: str | None = None) -> Product:
    title = (data.get("title") or "").strip()
    if len(title) < 3:
        raise ValidationError("عنوان محصول را کامل وارد کنید")
    category_id = data.get("category_id")
    if not category_id:
        raise ValidationError("دستهٔ محصول الزامی است")
    cat = db.query(Category).filter(
        Category.id == category_id, Category.market_id == market.id).first()
    if cat is None:
        raise NotFound("دستهٔ محصول در این بازار یافت نشد")
    if not cat.is_allowed:
        raise ValidationError("این دسته در بازار ممنوع است و قابل فروش نیست")

    product = Product(
        market_id=market.id,
        category_id=category_id,
        title=title,
        brand=data.get("brand"),
        description=data.get("description"),
        unit_label=data.get("unit_label"),
        images=data.get("images") or [],
        specs=data.get("specs") or {},
        source=source,
        external_product_id=external_product_id,
        created_by_id=user.id,
    )
    db.add(product)
    db.flush()
    return product


def import_product_from_supply_chain(db: Session, market: Market, user: User,
                                     external_product_id: str) -> Product:
    """وارد کردن کالا از کاتالوگ زنجیرهٔ تأمین.

    توجه: وجود کالا در کاتالوگ تأمین‌کننده به‌تنهایی مجوز عرضه در برج نیست؛
    عرضه همچنان باید تأیید مدیریت برج را بگیرد.
    """
    cache = db.query(ExternalCatalogCache).filter(
        ExternalCatalogCache.provider == "mock",
        ExternalCatalogCache.external_product_id == external_product_id,
    ).first()
    if cache is None:
        raise NotFound("این کالا در کاتالوگ تأمین‌کننده یافت نشد؛ کاتالوگ را هم‌گام کنید")

    existing = db.query(Product).filter(
        Product.market_id == market.id,
        Product.source == ProductSource.supply_chain,
        Product.external_product_id == external_product_id,
    ).first()
    if existing:
        return existing

    cat = db.query(Category).filter(
        Category.market_id == market.id, Category.name == (cache.category_name or "عمومی")).first()
    if cat is None:
        cat = Category(market_id=market.id, name=cache.category_name or "عمومی", is_allowed=True)
        db.flush()

    product = create_product(
        db, market, user,
        data={
            "title": cache.title,
            "category_id": cat.id,
            "unit_label": cache.unit_label,
            "description": (cache.payload or {}).get("description"),
            "images": (cache.payload or {}).get("images") or [],
            "specs": {"lead_time_hours": cache.lead_time_hours},
        },
        source=ProductSource.supply_chain,
        external_product_id=external_product_id,
    )
    db.add(ExternalMapping(
        provider="mock", entity_type="product",
        internal_id=product.id, external_id=external_product_id,
    ))
    db.flush()
    return product


def seller_can_sell_category(db: Session, seller_profile_id: int, category_id: int) -> bool:
    return db.query(SellerPermission).filter(
        SellerPermission.seller_profile_id == seller_profile_id,
        SellerPermission.category_id == category_id,
    ).first() is not None
