"""وابستگی‌های احراز هویت و کنترل دسترسی — همهٔ مجوزها در بک‌اند کنترل می‌شود."""
from typing import Annotated

from fastapi import Depends, Path, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

import jwt as pyjwt
from app.core.db import get_db
from app.core.errors import AuthError, PermissionDenied
from app.core.security import decode_token
from app.models import Membership, MarketRole, MembershipStatus, RoleAssignment, SellerProfile, SellerProfileStatus, User

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)] = None,
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise AuthError()
    try:
        user_id = decode_token(creds.credentials, expected_type="access")
    except pyjwt.ExpiredSignatureError:
        raise AuthError("توکن منقضی شده است")
    except pyjwt.InvalidTokenError:
        raise AuthError("توکن نامعتبر است")
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthError("کاربر غیرفعال است")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_db_session():
    return Depends(get_db)


def require_active_member(market_id: int = Path(...), db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    """عضویت فعال در همان بازار — دسترسی به بازار فقط با دانستن شناسه ممکن نیست."""
    m = db.query(Membership).filter(
        Membership.market_id == market_id,
        Membership.user_id == user.id,
        Membership.status == MembershipStatus.active,
    ).first()
    if m is None:
        raise PermissionDenied("شما عضو فعال این بازار نیستید")
    return m


def require_market_admin(market_id: int = Path(...), db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    if user.is_super_admin:
        return RoleAssignment(user_id=user.id, role=MarketRole.market_admin)  # مجاز
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id,
        RoleAssignment.user_id == user.id,
        RoleAssignment.role == MarketRole.market_admin,
        RoleAssignment.is_active == True,  # noqa: E712
    ).first()
    if ra is None:
        raise PermissionDenied("این عملیات نیازمند نقش مدیر برج است")
    return ra


def require_seller(market_id: int = Path(...), db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    sp = db.query(SellerProfile).filter(
        SellerProfile.market_id == market_id,
        SellerProfile.user_id == user.id,
        SellerProfile.status == SellerProfileStatus.approved,
    ).first()
    if sp is None:
        raise PermissionDenied("فروشندهٔ تأییدشده در این بازار نیستید")
    return sp


def require_delivery_agent(market_id: int = Path(...), db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id,
        RoleAssignment.user_id == user.id,
        RoleAssignment.role == MarketRole.delivery_agent,
        RoleAssignment.is_active == True,  # noqa: E712
    ).first()
    if ra is None and not user.is_super_admin:
        raise PermissionDenied("این عملیات نیازمند نقش نمایندهٔ تحویل است")
    return ra


def require_finance_officer(market_id: int = Path(...), db: Session = Depends(get_db),
                            user: User = Depends(get_current_user)):
    """مدیر برج یا حسابدار (مسئول مالی) — برای شارژ ماهانه و مالی برج."""
    if user.is_super_admin:
        return RoleAssignment(user_id=user.id, role=MarketRole.market_admin)
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id,
        RoleAssignment.user_id == user.id,
        RoleAssignment.role.in_([MarketRole.market_admin, "finance_officer"]),
        RoleAssignment.is_active == True,  # noqa: E712
    ).first()
    if ra is None:
        raise PermissionDenied("این عملیات نیازمند نقش مدیر برج یا حسابدار است")
    return ra


class Pagination:
    def __init__(self, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


PageParams = Annotated[Pagination, Depends()]
