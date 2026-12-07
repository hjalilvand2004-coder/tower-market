"""مسیرهای عمومی: سلام سرویس و بارگذاری فایل."""
from fastapi import APIRouter, Depends, UploadFile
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


@router.post("/uploads")
def upload(file: UploadFile, db: Session = Depends(get_db), user: CurrentUser = None):
    """بارگذاری تصویر (JPEG/PNG/WebP تا ۲ مگابایت) — خروجی: مسیر عمومی /uploads/..."""
    data = file.file.read()
    url = upload_service.save_image(data, content_type=file.content_type or "")
    return {"url": url}
