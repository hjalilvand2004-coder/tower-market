#!/usr/bin/env python3
"""پچ نسخهٔ ۱٫۱۲ بخش ۳ — me/admin alias endpoints، finance-role endpoint، serializers، مهاجرت."""
BASE = "/home/z/my-project/download/tower-market/backend"

# ───────────────── ۱) me.py — ساکن اسم مستعار خودش را تعریف می‌کند ─────────────────
p = f"{BASE}/app/api/v1/me.py"
src = open(p).read()
print("me.py imports:", src[:400].split("\n")[:6])
src += '''

class AliasIn(BaseModel):
    alias: str


@router.patch("/markets/{market_id}/me/alias")
def set_my_alias(market_id: int, payload: AliasIn, request: Request,
                 db: Session = Depends(get_db), user: CurrentUser = None):
    """تعریف اسم مستعار من در این برج — به‌جای نام واقعی در خرید و فروش نمایش داده می‌شود."""
    require_active_member(market_id=market_id, db=db, user=user)
    ip = request.client.host if request.client else None
    m = membership_service.set_alias(db, market_id, user_id=user.id, alias=payload.alias,
                                     actor=user, ip=ip)
    db.commit()
    return {"market_id": market_id, "alias": m.alias, "full_name": user.full_name}
'''
if "from pydantic import BaseModel" not in src:
    src = src.replace("from fastapi import APIRouter", "from pydantic import BaseModel\nfrom fastapi import APIRouter")
if "membership_service" not in src.split("@router")[0]:
    # import سرویس را به بخش importهای موجود اضافه کن
    src = src.replace("from app.services import", "from app.services import membership_service,", 1)
if "Request" not in src.split("@router")[0]:
    src = src.replace("from fastapi import APIRouter", "from fastapi import APIRouter, Request", 1)
open(p, "w").write(src)
print("me.py: alias endpoint ✓")

# ───────────────── ۲) admin.py — تخصیص نقش حسابدار + alias مدیر برج ─────────────────
p = f"{BASE}/app/api/v1/admin.py"
src = open(p).read()
src += '''

# ── نقش حسابدار (finance_officer) و اسم مستعار — نسخهٔ ۱٫۱۲ ──

FINANCE_ROLES = {"finance_officer"}  # نقش‌های قابل تخصیص توسط مدیر برج — فعلاً حسابدار


class FinanceRoleIn(BaseModel):
    grant: bool
    reason: str


@router.post("/memberships/{membership_id}/finance-role")
def set_finance_role(market_id: int, membership_id: int, payload: FinanceRoleIn, request: Request,
                     db: Session = Depends(get_db), _admin: None = Depends(require_market_admin)):
    """تخصیص یا سلب نقش حسابدار (مسئول مالی) به عضو برج — فقط مدیر برج."""
    m = db.get(Membership, membership_id)
    if m is None or m.market_id != market_id or m.status != MembershipStatus.active:
        raise NotFound("عضویت فعال یافت نشد")
    role = "finance_officer"
    if len(payload.reason.strip()) < 5:
        raise ValidationError("ثبت دلیل تخصیص/سلب نقش الزامی است")
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id, RoleAssignment.user_id == m.user_id,
        RoleAssignment.role == role).first()
    if payload.grant:
        if ra is None:
            ra = RoleAssignment(market_id=market_id, user_id=m.user_id, role=role,
                                is_active=True, granted_by_id=_admin.id)
            db.add(ra)
        else:
            ra.is_active = True
        action = "membership.role_grant"
    else:
        if ra is None or not ra.is_active:
            raise Conflict("این عضو نقش حسابدار ندارد")
        ra.is_active = False
        action = "membership.role_revoke"
    audit_service.log_action(db, action=action, market_id=market_id, actor=_admin,
                             actor_role="market_admin", entity_type="membership",
                             entity_id=m.id, after={"role": role, "grant": payload.grant,
                                                    "reason": payload.reason})
    notification_service.notify(
        db, m.user_id, type="membership.role",
        title="نقش حسابدار برج" if payload.grant else "سلب نقش حسابدار",
        body=("شما به‌عنوان حسابدار (مسئول مالی) برج منصوب شدید — به مالی برج و شارژ ماهانه دسترسی دارید."
              if payload.grant else "نقش حسابدار برج از شما سلب شد."),
        market_id=market_id)
    db.commit()
    return {"membership_id": m.id, "user_id": m.user_id, "role": role, "granted": payload.grant}


class AliasAdminIn(BaseModel):
    alias: str


@router.post("/memberships/{membership_id}/alias")
def set_member_alias(market_id: int, membership_id: int, payload: AliasAdminIn, request: Request,
                     db: Session = Depends(get_db), _admin: None = Depends(require_market_admin)):
    """تعریف اسم مستعار عضو توسط مدیر برج — در خرید و فروش به‌جای نام واقعی."""
    m = db.get(Membership, membership_id)
    if m is None or m.market_id != market_id or m.status != MembershipStatus.active:
        raise NotFound("عضویت فعال یافت نشد")
    ip = request.client.host if request.client else None
    membership_service.set_alias(db, market_id, user_id=m.user_id, alias=payload.alias,
                                 actor=_admin, ip=ip)
    db.commit()
    return {"membership_id": m.id, "user_id": m.user_id, "alias": m.alias}
'''
# imports لازم
if "Conflict" not in src.split("@router")[0]:
    src = src.replace("from app.core.errors import", "from app.core.errors import Conflict,", 1)
if "notification_service" not in src.split("@router")[0]:
    src = src.replace("from app.services import", "from app.services import notification_service,", 1)
if "membership_service" not in src.split("@router")[0]:
    src = src.replace("from app.services import notification_service,",
                      "from app.services import membership_service, notification_service,", 1)
open(p, "w").write(src)
print("admin.py: finance-role + alias ✓")
print("PATCH-3 DONE")
