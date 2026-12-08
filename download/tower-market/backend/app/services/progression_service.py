"""سرویس ارتقای مرحله‌ای نقش‌ها — سطح فروشندگی، شرایط ارتقا، بررسی فاقد تعارض، تنزل منصفانه.

- سطح فروشندهٔ آزمایشی → تأییدشده → باتجربه → همکار رفاهی → شریک منتخب.
- آستانه‌های عددی پس از شناخت حجم فعالیت هر برج باید تنظیم شوند؛ مقادیر پیش‌فرض
  نمونهٔ اولیه‌اند و در سیاست هر بازار قابل ویرایش هستند.
- تنزل منصفانه: کاهش کوتاه‌مدت امتیاز فوراً نقش را نمی‌گیرد؛ اخطار + فرصت اصلاح؛
  آستانهٔ تنزل پایین‌تر از آستانهٔ ارتقاست (hysteresis)؛ محدودیت اضطراری فقط موقت
  و قابل بازبینی (همان مکانیسم ModerationAction حکمرانی).
- لغو/تعلیق نقش سوابق را حذف نمی‌کند و سفارش‌های جاری از مسیر رسیدگی ادامه می‌یابد.
"""
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (CapabilityGrant, CapabilityKey, ModerationAction, ModerationStatus,
                        Notification, PerformanceEvent, PromotionApplication, PromotionReview,
                        PromotionStatus, ReputationDimension, RoleLevelPolicy, ScoreSnapshot,
                        ScoreStatus, SellerLevel, SellerOrder, SellerOrderStatus, TrainingCompletion,
                        User)
from app.services import audit_service, notification_service, reputation_service

LEVEL_ORDER = [lv.value for lv in SellerLevel]

LEVEL_TITLES_FA = {
    SellerLevel.trial: "فروشندهٔ آزمایشی",
    SellerLevel.verified: "فروشندهٔ تأییدشده",
    SellerLevel.experienced: "فروشندهٔ باتجربه",
    SellerLevel.welfare_partner: "همکار رفاهی",
    SellerLevel.selected_partner: "شریک منتخب",
}

TRAINING_COURSES_FA = {
    "responsible_selling": "فروش مسئولانه",
    "delivery_packaging": "تحویل و بسته‌بندی",
    "privacy_protection": "حفظ حریم خصوصی همسایه‌ها",
    "low_tension_comm": "ارتباط کم‌تنش",
    "campaign_accounting": "حساب‌وکتاب کمپین",
    "special_categories_safety": "ایمنی دسته‌های خاص کالا",
}


def ensure_levels(db: Session, market_id: int) -> list[RoleLevelPolicy]:
    """ساخت سیاست پیش‌فرض ۵ سطح برای بازار (idempotent) — اعداد نمونهٔ پایلوت‌اند."""
    existing = db.query(RoleLevelPolicy).filter(
        RoleLevelPolicy.market_id == market_id).count()
    if existing:
        return db.query(RoleLevelPolicy).filter(
            RoleLevelPolicy.market_id == market_id).order_by(RoleLevelPolicy.order_index).all()
    defaults = [
        (SellerLevel.trial, 0,
         {"max_active_offers": 3, "max_open_orders": 5},
         {},
         {}),
        (SellerLevel.verified, 1,
         {"max_active_offers": 8, "max_open_orders": 15},
         {"min_delivered_orders": 5, "min_sales_score": 75, "training_courses": ["responsible_selling"],
          "clean_record": True},
         {"warn_below": 60, "warn_grace_days": 14, "demote_below": 50, "min_samples": 5}),
        (SellerLevel.experienced, 2,
         {"max_active_offers": 15, "max_open_orders": 30},
         {"min_delivered_orders": 20, "min_sales_score": 80, "min_recent_periods": 2,
          "training_courses": ["responsible_selling", "delivery_packaging"], "clean_record": True},
         {"warn_below": 65, "warn_grace_days": 21, "demote_below": 55, "min_samples": 8}),
        (SellerLevel.welfare_partner, 3,
         {"max_active_offers": 20, "max_open_orders": 50, "can_lead_campaign": True},
         {"min_delivered_orders": 40, "min_sales_score": 85, "min_recent_periods": 3,
          "training_courses": ["campaign_accounting", "low_tension_comm"], "clean_record": True},
         {"warn_below": 70, "warn_grace_days": 21, "demote_below": 60, "min_samples": 12}),
        (SellerLevel.selected_partner, 4,
         {"max_active_offers": 30, "max_open_orders": 80, "can_lead_campaign": True},
         {"min_delivered_orders": 80, "min_sales_score": 85, "min_recent_periods": 3,
          "training_courses": ["campaign_accounting"], "clean_record": True,
          "requires_independent_review": True},
         {"warn_below": 72, "warn_grace_days": 30, "demote_below": 62, "min_samples": 15}),
    ]
    for level, idx, cap, crit, demote in defaults:
        db.add(RoleLevelPolicy(
            market_id=market_id, level=level, order_index=idx,
            title=LEVEL_TITLES_FA[level], badge_label=LEVEL_TITLES_FA[level],
            capacity=cap, promotion_criteria=crit, demotion=demote))
    db.flush()
    return db.query(RoleLevelPolicy).filter(
        RoleLevelPolicy.market_id == market_id).order_by(RoleLevelPolicy.order_index).all()


def current_level(db: Session, market_id: int, user_id: int) -> str:
    """سطح فعلی = آخرین سطح تصویب‌شده؛ بدون سابقه، آزمایشی است."""
    last = db.query(PromotionApplication).filter(
        PromotionApplication.market_id == market_id,
        PromotionApplication.user_id == user_id,
        PromotionApplication.status == PromotionStatus.approved,
    ).order_by(PromotionApplication.id.desc()).first()
    if last is not None:
        return last.target_level
    return SellerLevel.trial


def current_level_policy(db: Session, market_id: int, user_id: int) -> tuple[str, RoleLevelPolicy]:
    level = current_level(db, market_id, user_id)
    pol = db.query(RoleLevelPolicy).filter(
        RoleLevelPolicy.market_id == market_id, RoleLevelPolicy.level == level).first()
    if pol is None:
        ensure_levels(db, market_id)
        pol = db.query(RoleLevelPolicy).filter(
            RoleLevelPolicy.market_id == market_id, RoleLevelPolicy.level == level).first()
    return level, pol


def _seller_profile_id(db: Session, market_id: int, user_id: int) -> int | None:
    from app.models import SellerProfile
    sp = db.query(SellerProfile).filter(
        SellerProfile.market_id == market_id, SellerProfile.user_id == user_id).first()
    return sp.id if sp is not None else None


def check_criteria(db: Session, market_id: int, user_id: int, target_level: str) -> dict:
    """بررسی شروط ارتقا — خروجی شفاف برای کاربر؛ امتیاز خوب فقط «واجد بررسی» می‌سازد."""
    policies = ensure_levels(db, market_id)
    target = next((p for p in policies if p.level == target_level), None)
    if target is None:
        raise NotFound("سطح هدف یافت نشد")
    crit = target.promotion_criteria or {}
    sp_id = _seller_profile_id(db, market_id, user_id)

    delivered = 0
    if sp_id is not None:
        delivered = db.query(SellerOrder).filter(
            SellerOrder.seller_profile_id == sp_id,
            SellerOrder.status == SellerOrderStatus.delivered).count()

    snap = db.query(ScoreSnapshot).filter(
        ScoreSnapshot.market_id == market_id, ScoreSnapshot.user_id == user_id,
        ScoreSnapshot.dimension == ReputationDimension.sales_performance,
        ScoreSnapshot.is_latest == True).first()  # noqa: E712
    score, score_status = snap.score, (snap.status if snap else None)

    required_courses = list(crit.get("training_courses", []))
    verified_courses = db.query(TrainingCompletion).filter(
        TrainingCompletion.market_id == market_id,
        TrainingCompletion.user_id == user_id,
        TrainingCompletion.status == "verified",
        TrainingCompletion.course_key.in_(required_courses or ["-"])).count()

    open_violation = db.query(ModerationAction).filter(
        ModerationAction.market_id == market_id,
        ModerationAction.target_user_id == user_id,
        ModerationAction.status == ModerationStatus.active,
        ModerationAction.action_type.in_(["suspend_selling", "revoke_seller", "emergency_suspension"]),
    ).first()

    checks = [
        {"key": "min_delivered_orders", "label": "حداقل سفارش تحویل‌شدهٔ معتبر",
         "required": crit.get("min_delivered_orders", 0), "actual": delivered,
         "passed": delivered >= crit.get("min_delivered_orders", 0)},
        {"key": "min_sales_score", "label": "امتیاز عملکرد فروشندگی",
         "required": crit.get("min_sales_score", 0),
         "actual": score, "status": score_status,
         "note": None if score_status != ScoreStatus.insufficient_data else "داده ناکافی — تعداد نمونه کم است",
         "passed": bool(score is not None and score >= crit.get("min_sales_score", 0))},
        {"key": "training", "label": "دوره‌های آموزشی تأییدشده",
         "required": required_courses, "actual_verified": verified_courses,
         "passed": verified_courses >= len(required_courses)},
        {"key": "clean_record", "label": "نبود تخلف جدی تأییدشده و حل‌نشده",
         "required": bool(crit.get("clean_record")),
         "actual": None if open_violation is None else open_violation.action_type,
         "passed": open_violation is None},
    ]
    # روند: عملکرد مثبت در چند بازهٔ متوالی (عکس‌های اخیر)
    min_periods = crit.get("min_recent_periods", 0)
    if min_periods:
        recent = db.query(ScoreSnapshot).filter(
            ScoreSnapshot.market_id == market_id, ScoreSnapshot.user_id == user_id,
            ScoreSnapshot.dimension == ReputationDimension.sales_performance,
            ScoreSnapshot.score.isnot(None)).order_by(ScoreSnapshot.id.desc()).limit(min_periods).all()
        ok = len(recent) >= min_periods and all(s.score >= crit.get("min_sales_score", 0) for s in recent)
        checks.append({"key": "recent_periods", "label": "عملکرد مثبت در چند بازهٔ متوالی",
                       "required": min_periods, "actual": len(recent), "passed": ok})
    all_pass = all(c["passed"] for c in checks)
    return {"target_level": target_level, "checks": checks, "all_pass": all_pass,
            "note": "تکمیل شروط فقط شما را واجد بررسی می‌کند؛ تصمیم نهایی با "
                    "بررسی فاقد تعارض منافع است."}


def apply_promotion(db: Session, market_id: int, user: User, *, target_level: str,
                    motivation_note: str | None = None) -> PromotionApplication:
    """ثبت درخواست ارتقا — هر سطح فقط از سطح قبل؛ درخواست تکراری باز ممنوع."""
    policies = ensure_levels(db, market_id)
    cur, _ = current_level_policy(db, market_id, user.id)
    order = {p.level: p.order_index for p in policies}
    if target_level not in LEVEL_ORDER:
        raise ValidationError("سطح نامعتبر است")
    if order[target_level] != order[cur] + 1:
        raise Conflict("ارتقا فقط یک سطح در هر بار و از سطح فعلی ممکن است")
    open_app = db.query(PromotionApplication).filter(
        PromotionApplication.market_id == market_id,
        PromotionApplication.user_id == user.id,
        PromotionApplication.status.in_([PromotionStatus.submitted, PromotionStatus.in_review]),
    ).first()
    if open_app is not None:
        raise Conflict("درخواست باز دارید؛ تا رسیدگی، درخواست جدید ثبت نمی‌شود")
    check = check_criteria(db, market_id, user.id, target_level)
    app = PromotionApplication(
        market_id=market_id, user_id=user.id, current_level=cur,
        target_level=target_level, status=PromotionStatus.submitted,
        criteria_check=check, motivation_note=(motivation_note or "")[:1000] or None)
    db.add(app)
    db.flush()
    audit_service.log_action(db, action="progression.apply", market_id=market_id, actor=user,
                             entity_type="promotion_application", entity_id=app.id,
                             after={"target": target_level, "all_pass": check["all_pass"]})
    return app


def review_promotion(db: Session, actor: User, app: PromotionApplication, *, decision: str,
                     note: str, declared_conflict: bool = False,
                     conflict_note: str | None = None) -> PromotionReview:
    """بررسی درخواست — بررسی‌کننده نباید خودِ متقاضی باشد؛ تعارض اعلامی پرونده را به ادمین برمی‌گرداند."""
    if app.status not in (PromotionStatus.submitted, PromotionStatus.in_review):
        raise Conflict("این درخواست در وضعیت رسیدگی نیست")
    if decision not in ("approve", "reject"):
        raise ValidationError("تصمیم نامعتبر است")
    if actor.id == app.user_id:
        raise PermissionDenied("بررسی درخواست ارتقای خود ممنوع است — رسیدگی‌کننده باید فاقد تعارض منافع باشد")
    if declared_conflict:
        raise Conflict("با اعلام تعارض منافع، بررسی به شخص دیگری سپرده می‌شود؛ درخواست ثبت نشد")
    check = check_criteria(db, app.market_id, app.user_id, app.target_level)
    if decision == "approve" and not check["all_pass"]:
        raise Conflict("شروط ارتقا کامل نشده است؛ تصمیم تأیید ممکن نیست")
    rev = PromotionReview(application_id=app.id, reviewer_id=actor.id,
                          declared_conflict=declared_conflict, conflict_note=conflict_note,
                          decision=decision, checks=check, note=(note or "").strip() or None)
    db.add(rev)
    if decision == "approve":
        app.status = PromotionStatus.approved
        app.decided_at = now_utc()
        app.decided_by_id = actor.id
        app.decision_note = (note or "").strip() or None
        notification_service.notify(
            db, app.user_id, type="progression", market_id=app.market_id,
            title="ارتقای سطح شما تأیید شد",
            body=f"سطح جدید: {LEVEL_TITLES_FA.get(SellerLevel(app.target_level), app.target_level)}")
    else:
        app.status = PromotionStatus.rejected
        app.decided_at = now_utc()
        app.decided_by_id = actor.id
        app.decision_note = (note or "").strip() or None
    db.flush()
    audit_service.log_action(db, action=f"progression.{decision}", market_id=app.market_id,
                             actor=actor, entity_type="promotion_application", entity_id=app.id,
                             after={"target": app.target_level, "note": app.decision_note})
    return rev


def evaluate_demotion(db: Session, market_id: int, seller_user_id: int) -> dict:
    """کنترل افت سطح — اخطار پیش از تنزل؛ آستانهٔ تنزل پایین‌تر از ارتقا (hysteresis).

    این تابع باید در پردازش پس‌زمینه (پس از هر بازمحاسبهٔ امتیاز) فراخوانی شود.
    جریان: امتیاز زیر آستانهٔ هشدار و بدون اخطار قبلی → اخطار با فرصت اصلاح؛
    اخطار قبلی با تداوم امتیاز زیر آستانهٔ تنزل پس از پایان فرصت → تنزل یک سطح؛
    بهبود امتیاز بالای آستانهٔ هشدار → هیچ اقدامی (تنزل خودکار نداریم).
    """
    snap = db.query(ScoreSnapshot).filter(
        ScoreSnapshot.market_id == market_id, ScoreSnapshot.user_id == seller_user_id,
        ScoreSnapshot.dimension == ReputationDimension.sales_performance,
        ScoreSnapshot.is_latest == True).first()  # noqa: E712
    if snap is None or snap.status != ScoreStatus.active or snap.score is None:
        return {"action": "none", "reason": "no_active_score"}
    cur, pol = current_level_policy(db, market_id, seller_user_id)
    demote_cfg = pol.demotion or {}
    warn_below = demote_cfg.get("warn_below")
    demote_below = demote_cfg.get("demote_below")
    if warn_below is None or demote_below is None:
        return {"action": "none", "reason": "no_demotion_policy"}
    if snap.score >= warn_below:
        return {"action": "none", "reason": "score_ok", "score": snap.score}

    grace_days = demote_cfg.get("warn_grace_days", 14)
    demotions = db.query(PromotionApplication).filter(
        PromotionApplication.market_id == market_id,
        PromotionApplication.user_id == seller_user_id,
        PromotionApplication.is_demotion == True,  # noqa: E712
        PromotionApplication.status == PromotionStatus.rejected,
        PromotionApplication.decision_note.isnot(None),
    ).order_by(PromotionApplication.id.desc()).all()
    last_warn = next((r for r in demotions if (r.criteria_check or {}).get("warning")), None)

    if last_warn is None:
        # اخطار اول با فرصت اصلاح — نه تنزل فوری
        warn = PromotionApplication(
            market_id=market_id, user_id=seller_user_id, current_level=cur,
            target_level=cur, is_demotion=True, status=PromotionStatus.rejected,
            criteria_check={"warning": True, "score": snap.score, "warn_below": warn_below,
                            "demote_below": demote_below, "grace_days": grace_days},
            decision_note=f"اخطار افت امتیاز ({snap.score}) — فرصت اصلاح {grace_days} روز")
        db.add(warn)
        db.flush()
        notification_service.notify(
            db, seller_user_id, type="progression", market_id=market_id,
            title="اخطار افت امتیاز فروشندگی",
            body=f"امتیاز شما به {snap.score} رسیده است؛ تا {grace_days} روز فرصت اصلاح دارید. "
                 f"در صورت تداوم افت به زیر {demote_below}، سطح به نردبان پایین‌تر تعدیل می‌شود. "
                 "می‌توانید به داده‌های امتیاز اعتراض دهید.")
        return {"action": "warning", "score": snap.score, "grace_days": grace_days}

    if snap.score < demote_below and last_warn.updated_at < now_utc() - timedelta(days=grace_days):
        # پایان فرصت اصلاح با تداوم افت → تنزل یک سطح — سوابق و سفارش‌های جاری دست‌نخورده می‌مانند
        policies = ensure_levels(db, market_id)
        order = {p.level: p.order_index for p in policies}
        lower = [p for p in policies if p.order_index < order[cur]]
        if not lower:
            return {"action": "none", "reason": "already_lowest"}
        target = max(lower, key=lambda p: p.order_index)
        dem = PromotionApplication(
            market_id=market_id, user_id=seller_user_id, current_level=cur,
            target_level=target.level, is_demotion=True, status=PromotionStatus.approved,
            criteria_check={"demotion": True, "score": snap.score, "threshold": demote_below},
            decided_at=now_utc(), decided_by_id=None,
            decision_note=f"تنزل پس از پایان فرصت اصلاح — امتیاز {snap.score} زیر آستانهٔ {demote_below}")
        db.add(dem)
        db.flush()
        notification_service.notify(
            db, seller_user_id, type="progression", market_id=market_id,
            title="تعدیل سطح فروشندگی",
            body=f"سطح شما به «{target.title}» تعدیل شد؛ دلیل: تداوم افت امتیاز پس از فرصت اصلاح. "
                 "سوابق و سفارش‌های جاری محفوظ است؛ می‌توانید پس از بهبود، دوباره درخواست ارتقا دهید.")
        return {"action": "demoted", "from": cur, "to": target.level, "score": snap.score}
    return {"action": "warning_active", "score": snap.score,
            "grace_ends": (last_warn.updated_at + timedelta(days=grace_days)).isoformat()}


def require_capability(db: Session, market_id: int, user_id: int,
                       capability: CapabilityKey | str) -> CapabilityGrant:
    """توان پرریسک فقط با انتصاب رسمی — امتیاز/سطح فروشندگی جایگزین آن نیست."""
    now = now_utc()
    g = db.query(CapabilityGrant).filter(
        CapabilityGrant.market_id == market_id,
        CapabilityGrant.user_id == user_id,
        CapabilityGrant.capability == str(capability),
        CapabilityGrant.is_active == True).all()  # noqa: E712
    for row in g:
        if row.expires_at is None or row.expires_at > now:
            return row
        row.is_active = False  # منقضی — خودکار غیرفعال
        db.flush()
    raise PermissionDenied("این عملیات نیازمند انتصاب رسمی و مجوز جداگانه است (نه امتیاز)")


def grant_capability(db: Session, market_id: int, actor: User, *, user_id: int,
                     capability: CapabilityKey | str, appointment_ref: str, reason: str,
                     days: int | None = None) -> CapabilityGrant:
    """انتصاب رسمی توان پرریسک — امتیاز هیچ نقشی در آن ندارد؛ ممیزی کامل."""
    cap = str(capability)
    if cap not in {c.value for c in CapabilityKey}:
        raise ValidationError("توان نامعتبر است")
    if not appointment_ref.strip() or not reason.strip():
        raise ValidationError("مرجع انتصاب رسمی و دلیل الزامی است")
    from app.models import Membership, MembershipStatus, RoleAssignment
    m = db.query(Membership).filter(
        Membership.market_id == market_id, Membership.user_id == user_id,
        Membership.status == MembershipStatus.active).first()
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id, RoleAssignment.user_id == user_id,
        RoleAssignment.is_active == True).first()  # noqa: E712
    if m is None and ra is None:
        raise NotFound("مقصود انتصاب باید عضو فعال یا دارای نقش در همان برج باشد")
    g = CapabilityGrant(
        market_id=market_id, user_id=user_id, capability=cap,
        appointment_ref=appointment_ref.strip()[:200], reason=reason.strip(),
        expires_at=now_utc() + timedelta(days=days) if days else None,
        granted_by_id=actor.id)
    db.add(g)
    db.flush()
    audit_service.log_action(db, action="progression.grant_capability", market_id=market_id,
                             actor=actor, entity_type="capability_grant", entity_id=g.id,
                             after={"user_id": user_id, "capability": cap,
                                    "appointment_ref": appointment_ref})
    return g


def revoke_capability(db: Session, actor: User, grant: CapabilityGrant, note: str) -> CapabilityGrant:
    grant.is_active = False
    grant.revoked_at = now_utc()
    grant.revoked_by_id = actor.id
    grant.revoke_note = (note or "").strip() or None
    db.flush()
    audit_service.log_action(db, action="progression.revoke_capability", market_id=grant.market_id,
                             actor=actor, entity_type="capability_grant", entity_id=grant.id,
                             after={"note": note})
    return grant


def my_capabilities(db: Session, market_id: int, user_id: int) -> list[str]:
    now = now_utc()
    rows = db.query(CapabilityGrant).filter(
        CapabilityGrant.market_id == market_id, CapabilityGrant.user_id == user_id,
        CapabilityGrant.is_active == True).all()  # noqa: E712
    return [r.capability for r in rows if r.expires_at is None or r.expires_at > now]


def serialize_policy(pol: RoleLevelPolicy) -> dict:
    return {"level": pol.level, "title": pol.title, "badge_label": pol.badge_label,
            "order_index": pol.order_index, "capacity": pol.capacity,
            "promotion_criteria": pol.promotion_criteria, "demotion": pol.demotion}


def serialize_application(app: PromotionApplication) -> dict:
    return {"id": app.id, "user_id": app.user_id, "current_level": app.current_level,
            "target_level": app.target_level, "is_demotion": app.is_demotion,
            "status": app.status, "criteria_check": app.criteria_check,
            "motivation_note": app.motivation_note, "decision_note": app.decision_note,
            "decided_at": app.decided_at.isoformat() if app.decided_at else None,
            "created_at": app.created_at.isoformat()}


def notify_progression_snapshot(db: Session, market_id: int, user_id: int) -> None:
    """پس از هر بازمحاسبهٔ امتیاز، کنترل تنزل اجرا شود (پردازش پس‌زمینه)."""
    evaluate_demotion(db, market_id, user_id)
