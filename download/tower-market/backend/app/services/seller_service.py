"""فروشندگی: درخواست، تأیید دو سطحی (صلاحیت فروشنده + مجوز دسته‌ها)، تعلیق."""
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, ValidationError
from app.core.security import now_utc
from app.models import (ApprovalRequest, ApprovalStatus, ApprovalType, Category, MarketRole,
                        Membership, MembershipStatus, RoleAssignment, SellerPermission,
                        SellerProfile, SellerProfileStatus)
from app.services import audit_service, notification_service, membership_service


def submit_application(db: Session, market_id: int, user_id: int, *, data: dict) -> SellerProfile:
    existing = db.query(SellerProfile).filter(
        SellerProfile.market_id == market_id, SellerProfile.user_id == user_id).first()
    if existing is not None:
        if existing.status in (SellerProfileStatus.pending, SellerProfileStatus.approved):
            raise Conflict("درخواست فروشندگی شما قبلاً ثبت/تأیید شده است")

    membership = db.query(Membership).filter(
        Membership.market_id == market_id,
        Membership.user_id == user_id,
        Membership.status == MembershipStatus.active,
    ).first()
    if membership is None:
        raise ValidationError("برای فروشندگی باید عضو فعال بازار باشید")

    display_name = (data.get("display_name") or "").strip()
    if len(display_name) < 2:
        raise ValidationError("نام نمایشی فروشگاه را وارد کنید")
    if not data.get("proposed_categories"):
        raise ValidationError("حداقل یک دستهٔ پیشنهادی انتخاب کنید")

    if existing is None:
        profile = SellerProfile(market_id=market_id, user_id=user_id, status=SellerProfileStatus.draft)
        db.add(profile)
    else:
        profile = existing
    profile.display_name = display_name
    profile.description = data.get("description")
    profile.proposed_categories = data["proposed_categories"]
    profile.supply_methods = data.get("supply_methods") or []
    profile.delivery_methods = data.get("delivery_methods") or []
    profile.working_hours = data.get("working_hours") or {}
    profile.settlement_info = data.get("settlement_info") or {}
    profile.status = SellerProfileStatus.pending
    profile.submitted_at = now_utc()
    profile.note = None
    db.flush()

    approval = ApprovalRequest(
        market_id=market_id,
        type=ApprovalType.seller_application,
        seller_profile_id=profile.id,
        payload={"display_name": display_name,
                 "proposed_categories": data["proposed_categories"],
                 "description": data.get("description"),
                 "supply_methods": data.get("supply_methods"),
                 "delivery_methods": data.get("delivery_methods"),
                 "working_hours": data.get("working_hours")},
        status=ApprovalStatus.pending,
        requested_by_id=user_id,
    )
    db.add(approval)
    db.flush()

    notification_service.notify_market_admins(
        db, market_id, type="seller.applied", title="درخواست فروشندگی جدید",
        body=f"«{display_name}» برای فروشندگی درخواست داد.",
        payload={"approval_id": approval.id},
    )
    audit_service.log_action(db, action="seller.apply", market_id=market_id,
                             entity_type="seller_profile", entity_id=profile.id,
                             after={"status": profile.status})
    return profile


def approve_application(db: Session, approval: ApprovalRequest, admin_id: int, *,
                        approved_categories: list[int], note: str | None = None) -> SellerProfile:
    profile = db.get(SellerProfile, approval.seller_profile_id)
    if profile is None:
        raise NotFound("پروفایل فروشنده یافت نشد")
    if profile.status != SellerProfileStatus.pending:
        raise Conflict("این درخواست در وضعیت بررسی نیست")

    cats = db.query(Category).filter(
        Category.id.in_(approved_categories), Category.market_id == profile.market_id,
        Category.is_allowed == True,  # noqa: E712
    ).all()
    if not cats:
        raise ValidationError("حداقل یک دستهٔ مجاز باید تأیید شود")

    profile.status = SellerProfileStatus.approved
    profile.approved_at = now_utc()
    profile.decided_by_id = admin_id
    profile.note = note

    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == profile.market_id,
        RoleAssignment.user_id == profile.user_id,
        RoleAssignment.role == MarketRole.seller,
    ).first()
    if ra is None:
        db.add(RoleAssignment(market_id=profile.market_id, user_id=profile.user_id,
                              role=MarketRole.seller, granted_by_id=admin_id, created_at=now_utc()))
    else:
        ra.is_active = True

    db.query(SellerPermission).filter(SellerPermission.seller_profile_id == profile.id).delete()
    for c in cats:
        db.add(SellerPermission(seller_profile_id=profile.id, category_id=c.id,
                                allowed_by_id=admin_id, created_at=now_utc()))

    approval.status = ApprovalStatus.approved
    approval.decided_by_id = admin_id
    approval.decided_at = now_utc()
    approval.note = note
    approval.payload = {**(approval.payload or {}), "approved_categories": approved_categories}

    notification_service.notify(
        db, profile.user_id, type="seller.approved", title="تأیید فروشندگی",
        body="درخواست فروشندگی شما تأیید شد؛ حالا می‌توانید عرضه‌های خود را ثبت و برای تأیید ارسال کنید.",
        market_id=profile.market_id,
    )
    audit_service.log_action(db, action="seller.approve", market_id=profile.market_id,
                             actor_role="market_admin", entity_type="seller_profile",
                             entity_id=profile.id,
                             after={"status": "approved", "categories": approved_categories})
    return profile


def reject_application(db: Session, approval: ApprovalRequest, admin_id: int,
                       note: str | None = None) -> SellerProfile:
    profile = db.get(SellerProfile, approval.seller_profile_id)
    profile.status = SellerProfileStatus.rejected
    profile.decided_by_id = admin_id
    profile.note = note
    approval.status = ApprovalStatus.rejected
    approval.decided_by_id = admin_id
    approval.decided_at = now_utc()
    approval.note = note
    notification_service.notify(
        db, profile.user_id, type="seller.rejected", title="رد درخواست فروشندگی",
        body=note or "درخواست فروشندگی شما رد شد.", market_id=profile.market_id,
    )
    audit_service.log_action(db, action="seller.reject", market_id=profile.market_id,
                             actor_role="market_admin", entity_type="seller_profile",
                             entity_id=profile.id, after={"status": "rejected", "note": note})
    return profile


def set_seller_status(db: Session, profile: SellerProfile, admin_id: int,
                      *, status: SellerProfileStatus, note: str | None = None) -> SellerProfile:
    if status not in (SellerProfileStatus.approved, SellerProfileStatus.suspended):
        raise ValidationError("وضعیت نامعتبر برای تغییر دستی")
    profile.status = status
    profile.note = note
    deactivate = status == SellerProfileStatus.suspended
    db.query(RoleAssignment).filter(
        RoleAssignment.market_id == profile.market_id,
        RoleAssignment.user_id == profile.user_id,
        RoleAssignment.role == MarketRole.seller,
    ).update({"is_active": not deactivate})
    notification_service.notify(
        db, profile.user_id,
        type=f"seller.{status}", title="تعلیق فروشندگی" if deactivate else "فعال‌سازی فروشندگی",
        body=note, market_id=profile.market_id,
    )
    audit_service.log_action(db, action=f"seller.{status}", market_id=profile.market_id,
                             actor_role="market_admin", entity_type="seller_profile",
                             entity_id=profile.id, after={"status": status})
    return profile
