"""ورود با شماره موبایل و رمز یک‌بارمصرف — با محدودسازی نرخ و انقضا و سقف تلاش."""
import re
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AuthError, Conflict, Gone, RateLimited, ValidationError
from app.core.security import (create_access_token, create_refresh_token, generate_numeric_code,
                               hash_secret, now_utc, verify_secret)
from app.models import OtpRequest, RefreshTokenRecord, User

_PHONE_RE = re.compile(r"^09\d{9}$")


def normalize_phone(phone: str) -> str:
    p = (phone or "").strip().replace("۰", "0").replace("۱", "1").replace("۲", "2").replace(
        "۳", "3").replace("۴", "4").replace("۵", "5").replace("۶", "6").replace("۷", "7").replace(
        "۸", "8").replace("۹", "9")
    if p.startswith("+98"):
        p = "0" + p[3:]
    if p.startswith("98") and len(p) == 12:
        p = "0" + p[2:]
    if not _PHONE_RE.match(p):
        raise ValidationError("شماره موبایل معتبر نیست (نمونه: 09123456789)")
    return p


def request_otp(db: Session, phone: str, *, purpose: str = "login", ip: str | None = None) -> dict:
    s = get_settings()
    phone = normalize_phone(phone)

    window_start = now_utc() - timedelta(minutes=s.otp_request_window_minutes)
    recent = db.query(OtpRequest).filter(
        OtpRequest.phone == phone,
        OtpRequest.created_at >= window_start,
    ).count()
    if recent >= s.otp_request_limit:
        raise RateLimited("درخواست کد بیش از حد مجاز؛ چند دقیقه بعد تلاش کنید")

    code = generate_numeric_code(s.otp_length)
    db.add(OtpRequest(
        phone=phone,
        purpose=purpose,
        code_hash=hash_secret(code),
        expires_at=now_utc() + timedelta(seconds=s.otp_expire_seconds),
        ip=ip,
    ))
    # TODO(تولید): ارسال SMS واقعی
    result = {"expires_in": s.otp_expire_seconds}
    if s.otp_dev_mode:
        result["dev_code"] = code  # فقط توسعه
    return result


def verify_otp(db: Session, phone: str, code: str, *, purpose: str = "login") -> User:
    phone = normalize_phone(phone)
    otp = db.query(OtpRequest).filter(
        OtpRequest.phone == phone,
        OtpRequest.purpose == purpose,
        OtpRequest.consumed_at.is_(None),
        OtpRequest.expires_at > now_utc(),
    ).order_by(OtpRequest.id.desc()).first()
    if otp is None:
        raise AuthError("کد فعال یافت نشد؛ دوباره درخواست کنید")

    s = get_settings()
    if otp.attempts >= s.otp_max_attempts:
        raise Gone("سقف تلاش برای این کد پر شده است؛ کد جدید بگیرید")

    otp.attempts += 1
    if not verify_secret(code.strip(), otp.code_hash):
        raise AuthError("کد واردشده نادرست است")

    otp.consumed_at = now_utc()
    user = get_or_create_user(db, phone)
    user.last_login_at = now_utc()
    return user


def get_or_create_user(db: Session, phone: str) -> User:
    user = db.query(User).filter(User.phone == phone).first()
    if user is None:
        user = User(phone=phone)
        db.add(user)
        db.flush()
    return user


def issue_tokens(db: Session, user: User) -> dict:
    access = create_access_token(user.id)
    refresh = create_refresh_token(user.id)
    db.add(RefreshTokenRecord(
        user_id=user.id,
        token_hash=hash_secret(refresh),
        expires_at=now_utc() + timedelta(days=get_settings().refresh_token_expire_days),
    ))
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer"}


def refresh_tokens(db: Session, refresh_token: str) -> dict:
    from app.core.security import decode_token
    try:
        user_id = decode_token(refresh_token, expected_type="refresh")
    except Exception:
        raise AuthError("توکن تازه‌سازی نامعتبر است")

    rec = db.query(RefreshTokenRecord).filter(
        RefreshTokenRecord.user_id == user_id,
        RefreshTokenRecord.revoked_at.is_(None),
    ).order_by(RefreshTokenRecord.id.desc()).first()
    if rec is None or not verify_secret(refresh_token, rec.token_hash):
        raise AuthError("توکن تازه‌سازی شناسایی نشد")

    rec.revoked_at = now_utc()  # rotation: توکن قبلی باطل
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthError("کاربر غیرفعال است")
    return issue_tokens(db, user)


def verify_admin_pin(user: User, pin: str | None) -> None:
    """احراز هویت قوی‌تر برای مدیران: اگر PIN تنظیم شده باشد، هنگام ورود باید وارد شود."""
    if user.admin_pin_hash is None:
        return
    if not pin:
        raise AuthError("ورود مدیر نیازمند PIN است", code="admin_pin_required")
    if not verify_secret(pin, user.admin_pin_hash):
        raise AuthError("PIN مدیر نادرست است")


def set_admin_pin(db: Session, user: User, pin: str) -> None:
    if len(pin) < 4 or not pin.isdigit():
        raise ValidationError("PIN باید ۴ تا ۸ رقم باشد")
    user.admin_pin_hash = hash_secret(pin)


def revoke_all_user_tokens(db: Session, user_id: int) -> None:
    db.query(RefreshTokenRecord).filter(
        RefreshTokenRecord.user_id == user_id,
        RefreshTokenRecord.revoked_at.is_(None),
    ).update({"revoked_at": now_utc()})
