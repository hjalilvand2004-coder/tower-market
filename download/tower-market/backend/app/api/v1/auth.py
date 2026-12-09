"""احراز هویت: OTP + توکن."""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser
from app.core.db import get_db
from app.models import MarketRole, RoleAssignment
from app.services import audit_service, otp_service
from app.api.v1.serializers import serialize_user


def _mask_phone(phone: str) -> str:
    """۰۹۱۲***۴۵۶۷ — برای لاگ، بدون افشای کامل شماره."""
    return f"{phone[:4]}***{phone[-4:]}" if len(phone) >= 8 else phone

router = APIRouter(prefix="/auth", tags=["auth"])


class OtpRequestIn(BaseModel):
    phone: str
    purpose: str = "login"


class OtpVerifyIn(BaseModel):
    phone: str
    code: str
    admin_pin: str | None = None


class RefreshIn(BaseModel):
    refresh_token: str


@router.post("/otp/request")
def otp_request(payload: OtpRequestIn, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    result = otp_service.request_otp(db, payload.phone, purpose=payload.purpose, ip=ip)
    db.commit()
    return {"ok": True, **result}


@router.post("/otp/verify")
def otp_verify(payload: OtpVerifyIn, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    try:
        user = otp_service.verify_otp(db, payload.phone, payload.code)
        otp_service.verify_admin_pin(user, payload.admin_pin)
    except Exception:
        # لاگ تلاش ناموفق ورود — برای گزارش امنیتی ابرمدیر (بدون افشای کد/شمارهٔ کامل)
        audit_service.log_action(db, action="auth.login_failed", actor=None,
                                 entity_type="auth_attempt",
                                 after={"phone_masked": _mask_phone(payload.phone), "ip": ip})
        db.commit()
        raise
    tokens = otp_service.issue_tokens(db, user)
    audit_service.log_action(db, action="auth.login", actor=user, entity_type="user",
                             entity_id=user.id, after={"ip": ip})
    roles = [
        {"market_id": ra.market_id, "role": ra.role}
        for ra in db.query(RoleAssignment).filter(
            RoleAssignment.user_id == user.id, RoleAssignment.is_active == True,  # noqa: E712
        ).all()
    ]
    if user.is_super_admin:
        roles.append({"market_id": None, "role": MarketRole.market_admin})
    db.commit()
    return {"user": serialize_user(user, own=True), **tokens, "roles": roles}


@router.post("/logout")
def logout(request: Request, db: Session = Depends(get_db),
           user: CurrentUser = None):
    """ثبت رویداد خروج — توکن سمت کلاینت دور ریخته می‌شود؛ اینجا فقط لاگ می‌شود."""
    ip = request.client.host if request.client else None
    audit_service.log_action(db, action="auth.logout", actor=user, entity_type="user",
                             entity_id=user.id, after={"ip": ip})
    db.commit()
    return {"ok": True}


@router.post("/refresh")
def refresh(payload: RefreshIn, db: Session = Depends(get_db)):
    tokens = otp_service.refresh_tokens(db, payload.refresh_token)
    db.commit()
    return tokens
