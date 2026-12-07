"""بارگذاری تصاویر — اعتبارسنجی پسوند/امضای باینری/حجم؛ ذخیرهٔ محلی (S3 در تولید)."""
import secrets
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import get_settings
from app.core.errors import ValidationError

ALLOWED = {
    "image/jpeg": (".jpg", b"\xff\xd8\xff"),
    "image/png": (".png", b"\x89PNG"),
    "image/webp": (".webp", b"RIFF"),
}


def save_image(data: bytes, *, content_type: str) -> str:
    s = get_settings()
    if content_type not in ALLOWED:
        raise ValidationError("فقط تصویر JPEG/PNG/WebP مجاز است")
    ext, magic = ALLOWED[content_type]
    if len(data) == 0:
        raise ValidationError("فایل خالی است")
    if len(data) > s.max_upload_mb * 1024 * 1024:
        raise ValidationError(f"حجم فایل بیش از {s.max_upload_mb} مگابایت است")
    if not data.startswith(magic):
        raise ValidationError("محتوای فایل با نوع اعلام‌شده همخوان نیست")

    now = datetime.now(timezone.utc)
    rel_dir = Path(s.upload_dir) / f"{now:%Y}/{now:%m}"
    rel_dir.mkdir(parents=True, exist_ok=True)
    fname = f"{secrets.token_hex(10)}{ext}"
    (rel_dir / fname).write_bytes(data)
    return f"/uploads/{now:%Y}/{now:%m}/{fname}"
