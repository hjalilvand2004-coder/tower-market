"""وبهوک سامانه‌های خارجی (با امضای HMAC) و ابزارهای کاتالوگ تأمین."""
import json

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser
from app.core.errors import NotFound, PermissionDenied, ValidationError
from app.models import ExternalCatalogCache, MarketRole, Offer, Product, RoleAssignment, SellerProfile
from app.services import integration_service

router = APIRouter(tags=["integrations"])


@router.post("/integrations/{provider}/webhooks")
async def provider_webhook(provider: str, request: Request, db: Session = Depends(get_db),
                           x_signature: str | None = Header(default=None)):
    """دریافت رخداد سامانهٔ تأمین — احراز هویت با امضای HMAC + dedupe با event_id."""
    body = await request.body()
    try:
        payload = json.loads(body)
    except ValueError:
        raise ValidationError("JSON نامعتبر")
    result = integration_service.handle_webhook(
        db, provider, body=body, signature=x_signature,
        sent_event_id=payload.get("event_id"),
        event_type=payload.get("type") or "",
        data=payload.get("data") or {},
    )
    db.commit()
    return result


@router.get("/integrations/supply/catalog")
def supply_catalog(db: Session = Depends(get_db), user: CurrentUser = None,
                   provider: str | None = None):
    """کاتالوگ تأمین‌کننده برای فروشندگان/مدیران (برای وارد کردن کالا)."""
    q = db.query(ExternalCatalogCache)
    if provider:
        q = q.filter(ExternalCatalogCache.provider == provider)
    rows = q.order_by(ExternalCatalogCache.title).limit(200).all()
    return {"items": [{
        "external_product_id": r.external_product_id, "title": r.title,
        "category": r.category_name, "unit": r.unit_label,
        "base_price_rials": r.base_price_rials, "available_qty": r.available_qty,
        "lead_time_hours": r.lead_time_hours,
        "fetched_at": r.fetched_at.isoformat() if r.fetched_at else None,
    } for r in rows]}


@router.post("/integrations/supply/offers/{offer_id}/refresh-stock")
def refresh_stock(offer_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    """بروزرسانی موجودی لحظه‌ای یک عرضهٔ زنجیره‌ای — فروشندهٔ صاحب یا مدیر بازار."""
    offer = db.get(Offer, offer_id)
    if offer is None:
        raise NotFound("عرضه یافت نشد")
    profile = db.get(SellerProfile, offer.seller_profile_id)
    is_owner = profile is not None and profile.user_id == user.id
    is_admin = user.is_super_admin or db.query(RoleAssignment).filter(
        RoleAssignment.market_id == offer.market_id,
        RoleAssignment.user_id == user.id,
        RoleAssignment.role == MarketRole.market_admin,
        RoleAssignment.is_active == True,  # noqa: E712
    ).first() is not None
    if not (is_owner or is_admin):
        raise PermissionDenied("اجازهٔ بروزرسانی این عرضه را ندارید")

    product = db.get(Product, offer.product_id)
    if not product.external_product_id:
        raise NotFound("این عرضه به کالای زنجیرهٔ تأمین متصل نیست")
    stock = integration_service.refresh_stock_for_offer(db, offer_id)
    db.commit()
    return {"offer_id": offer.id, **stock}
