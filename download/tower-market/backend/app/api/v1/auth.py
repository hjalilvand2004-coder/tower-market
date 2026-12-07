"""احراز هویت: OTP + توکن."""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models import MarketRole, RoleAssignment
from app.services import otp_service
from app.api.v1.serializers import serialize_user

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
def otp_verify(payload: OtpVerifyIn, db: Session = Depends(get_db)):
    user = otp_service.verify_otp(db, payload.phone, payload.code)
    otp_service.verify_admin_pin(user, payload.admin_pin)
    tokens = otp_service.issue_tokens(db, user)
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


@router.post("/refresh")
def refresh(payload: RefreshIn, db: Session = Depends(get_db)):
    tokens = otp_service.refresh_tokens(db, payload.refresh_token)
    db.commit()
    return tokens
