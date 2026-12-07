"""مسیرهای عمومی: سلام سرویس، آمار لندینگ و بارگذاری فایل."""
from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import CurrentUser
from app.core.errors import ValidationError
from app.services import upload_service

router = APIRouter(tags=["misc"])


@router.get("/health")
def health():
    return {"ok": True, "app": get_settings().app_name}


@router.get("/public/stats")
def public_stats(db: Session = Depends(get_db)):
    """آمار زندهٔ عمومی برای صفحهٔ معرفی سامانه (بدون احراز هویت)."""
    from app.models import Market, Membership, Offer, OfferStatus, SellerProfile, User
    markets = db.query(func.count(Market.id)).scalar() or 0
    members = db.query(func.count(Membership.id)).filter(Membership.status == "active").scalar() or 0
    offers = db.query(func.count(Offer.id)).filter(Offer.status == OfferStatus.active).scalar() or 0
    sellers = db.query(func.count(SellerProfile.id)).filter(SellerProfile.status == "approved").scalar() or 0
    users = db.query(func.count(User.id)).scalar() or 0
    return {
        "markets": markets, "active_members": members, "active_offers": offers,
        "approved_sellers": sellers, "users": users,
    }


@router.post("/uploads")
def upload(file: UploadFile, db: Session = Depends(get_db), user: CurrentUser = None):
    """بارگذاری تصویر (JPEG/PNG/WebP تا ۲ مگابایت) — خروجی: مسیر عمومی /uploads/..."""
    data = file.file.read()
    url = upload_service.save_image(data, content_type=file.content_type or "")
    return {"url": url}
