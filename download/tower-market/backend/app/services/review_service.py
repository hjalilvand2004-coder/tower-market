"""سرویس داوری عرضه — مسیر بررسی متناسب، رأی مستقل، نصاب، تعارض منافع، نسخه‌بندی و اعتراض (v1.16).

اصول: بررسی ساده همان تأیید فعلی مدیر است و هر عرضه به کمیته نمی‌رود؛ مدرک الزامی ایمنی
با قیمت خوب یا تأیید مدیر جبران نمی‌شود؛ کمبود داور یا پایان مهلت، تأیید خودکار نمی‌شود؛
سفارش پرداخت‌شده بر اساس شرایط نسخهٔ خودش باقی می‌ماند.
"""
import hashlib
import json
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.errors import Conflict, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (AppealStatus, AssignmentStatus, Category, MarketRole, Offer, OfferCaseStatus,
                        OfferReviewAppeal, OfferReviewAssignment, OfferReviewCase, OfferReviewDecision,
                        OfferReviewVote, OfferStatus, PanelDecisionMode, PanelMemberRole,
                        PanelTermStatus, Product, ReviewOutcome, ReviewPath, ReviewPanel,
                        ReviewPanelMember, ReviewPanelTerm, ReviewRubricVersion, ReviewVoteChoice,
                        RoleAssignment, SellerProfile, User)
from app.services import audit_service, notification_service

# تغییرهای مؤثر که داوری مجدد را الزامی می‌کنند (اصلاح غلط املایی نیاز به داوری دوباره ندارد)
SUBSTANTIVE_FIELDS = {"price_rials", "unit_qty", "storage_conditions", "expiry_note",
                      "delivery_methods", "delivery_fee_rials", "min_order_qty",
                      "max_order_qty"}

BLOCKING_KIND = "blocking"


def subject_hash(offer: Offer) -> str:
    """اثرانگشت محتوای فروش — فقط تغییرهای مؤثر hash را عوض می‌کنند؛ غلط املایی نه."""
    pending = offer.pending_changes or {}
    stable = {}
    for f in SUBSTANTIVE_FIELDS:
        stable[f] = pending.get(f, getattr(offer, f, None))
    raw = json.dumps(stable, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def ensure_rubric(db: Session, market_id: int, admin_id: int | None = None) -> ReviewRubricVersion:
    """فرم معیارها نسخه‌دار است — اگر برج نسخه‌ای ندارد، نسخهٔ پیش‌فرض ساخته می‌شود."""
    rv = db.query(ReviewRubricVersion).filter(
        ReviewRubricVersion.market_id == market_id).order_by(
        ReviewRubricVersion.version_no.desc()).first()
    if rv is not None:
        return rv
    criteria = [
        {"key": "legality_safety", "title": "مجاز بودن و ایمنی", "kind": BLOCKING_KIND,
         "question": "مدارک، هشدارها و شرایط نگهداری لازم برای این دسته وجود دارند؟"},
        {"key": "accuracy", "title": "تطابق و صداقت عرضه", "kind": "advisory",
         "question": "وزن، اجزا، کیفیت، زمان تحویل و ادعاها روشن و قابل بررسی‌اند؟"},
        {"key": "economics", "title": "صرفهٔ اقتصادی", "kind": "advisory",
         "question": "قیمت نهایی با گزینهٔ واقعاً مشابه چه نسبتی دارد؟"},
        {"key": "feasibility", "title": "قابلیت اجرا", "kind": "advisory",
         "question": "فروشنده ظرفیت تأمین و مسیر تحویل/مرجوعی عملی دارد؟"},
        {"key": "coi_resources", "title": "تعارض منافع و منابع برج", "kind": BLOCKING_KIND,
         "question": "استفاده از فروشگاه، بودجه یا سهمیهٔ برج شفاف و بی‌طرفانه است؟"},
    ]
    rv = ReviewRubricVersion(market_id=market_id, version_no=1, criteria=criteria,
                             created_by_id=admin_id)
    db.add(rv)
    db.flush()
    return rv


def active_term(db: Session, panel: ReviewPanel) -> ReviewPanelTerm | None:
    t = db.query(ReviewPanelTerm).filter(
        ReviewPanelTerm.panel_id == panel.id,
        ReviewPanelTerm.status == PanelTermStatus.active).order_by(
        ReviewPanelTerm.id.desc()).first()
    if t is None:
        return None
    now = now_utc()
    if t.ends_at is not None and now > t.ends_at:
        return None  # دورهٔ تمام‌شده تخصیص جدید نمی‌دهد؛ تأیید خودکار هم رخ نمی‌دهد
    return t


def route_for_offer(db: Session, offer: Offer) -> ReviewPath:
    """تعیین مسیر بررسی بر اساس دسته و سیاست برج — هر فروش کوچکی از کمیته عبور نمی‌کند."""
    product = db.get(Product, offer.product_id)
    cat = db.get(Category, product.category_id) if product and product.category_id else None
    cat_name = (cat.name or "") if cat else ""
    if cat and not cat.is_allowed:
        return ReviewPath.halt
    risky = any(k in cat_name for k in ("غذای تازه", "پروتئین", "لبنیات", "دارو", "آرایشی"))
    if risky:
        return ReviewPath.specialist
    if offer.supply_source == "supply_chain" or (offer.delivery_methods and "agent" in offer.delivery_methods):
        return ReviewPath.economic
    return ReviewPath.specialist if cat and _governed(db, offer.market_id, cat.id) else ReviewPath.simple


def _governed(db: Session, market_id: int, category_id: int) -> bool:
    """دستهٔ مشمول سیاست برج: هنگام تشکیل هیئت، دسته‌ها در دامنهٔ هیئت ثبت می‌شوند."""
    return db.query(ReviewPanel).filter(
        ReviewPanel.market_id == market_id,
        ReviewPanel.is_active == True,  # noqa: E712
        ReviewPanel.scope_category_ids.contains(category_id),
    ).first() is not None


def group_review_required(db: Session, market_id: int, category_id: int | None) -> bool:
    """الزام بررسی گروهی دسته — فقط با قاعدهٔ صریح سیاست روشن می‌شود (پیش‌فرض خاموش)؛
    عرضه‌های موجود ناگهان وارد داوری گروهی نمی‌شوند."""
    if category_id is None:
        return False
    from app.services import feature_service
    try:
        status, reason = feature_service.effective_status(
            db, market_id, "review", "require_group_review",
            role=MarketRole.market_admin, category_id=category_id)
    except Exception:
        return False
    if reason is None:          # هیچ قاعده‌ای ثبت نشده است — مسیر سادهٔ فعلی
        return False
    if status == "disabled":
        return False
    if status == "pilot_only" and feature_service.check_pilot(db, market_id, "review", status):
        return False
    return _governed(db, market_id, category_id)


def create_case(db: Session, offer: Offer, requested_by_id: int | None,
                path: ReviewPath | None = None, panel: ReviewPanel | None = None) -> OfferReviewCase:
    rubric = ensure_rubric(db, offer.market_id)
    if panel is None:
        product = db.get(Product, offer.product_id)
        cid = product.category_id if product else None
        panel = db.query(ReviewPanel).filter(
            ReviewPanel.market_id == offer.market_id,
            ReviewPanel.is_active == True,  # noqa: E712
            ReviewPanel.scope_category_ids.contains(cid),
        ).order_by(ReviewPanel.id.desc()).first() if cid else None
    if panel is None:
        raise ValidationError("برای این دسته هیئت داوری فعالی ثبت نشده است")
    case_path = path or route_for_offer(db, offer)
    case = OfferReviewCase(
        market_id=offer.market_id, offer_id=offer.id,
        offer_version_id=offer.active_version_id,
        subject_hash=subject_hash(offer),
        path=case_path.value if hasattr(case_path, "value") else case_path,
        status=OfferCaseStatus.submitted,
        panel_id=panel.id, rubric_version_id=rubric.id,
        requested_by_id=requested_by_id,
        deadline=now_utc() + timedelta(hours=panel.response_deadline_hours),
    )
    db.add(case)
    db.flush()
    audit_service.log_action(db, action="review.case.create", market_id=offer.market_id,
                             actor_role="seller", entity_type="offer_review_case",
                             entity_id=case.id,
                             after={"offer_id": offer.id, "path": case.path, "panel_id": panel.id})
    return case


def submit_for_review(db: Session, offer: Offer, user: User) -> OfferReviewCase:
    """ثبت ایده/عرضه برای بررسی — ورود به مسیر داوری، مجوز فروش یا پرداخت نیست."""
    open_status = [OfferCaseStatus.submitted, OfferCaseStatus.assigned, OfferCaseStatus.voting,
                   OfferCaseStatus.awaiting_manager, OfferCaseStatus.appealed, OfferCaseStatus.returned]
    existing = db.query(OfferReviewCase).filter(
        OfferReviewCase.offer_id == offer.id,
        OfferReviewCase.status.in_(open_status),
        OfferReviewCase.subject_hash == subject_hash(offer),
    ).first()
    if existing is not None:
        raise Conflict("برای همین نسخهٔ عرضه یک پروندهٔ بررسی باز وجود دارد")
    case = create_case(db, offer, requested_by_id=user.id)
    seller = db.get(SellerProfile, offer.seller_profile_id)
    if seller:
        notification_service.notify(
            db, seller.user_id, type="review.case.created", title="پروندهٔ بررسی عرضه ثبت شد",
            body="پروندهٔ عرضهٔ شما وارد مسیر بررسی شد؛ نتیجه با دلیل روشن اعلام می‌شود.",
            market_id=offer.market_id)
    return case


def _panel_member(db: Session, panel_id: int, user_id: int) -> ReviewPanelMember | None:
    return db.query(ReviewPanelMember).filter(
        ReviewPanelMember.panel_id == panel_id,
        ReviewPanelMember.user_id == user_id,
        ReviewPanelMember.is_active == True,  # noqa: E712
    ).first()


def _seller_user_id(db: Session, offer_id: int) -> int | None:
    offer = db.get(Offer, offer_id)
    if offer is None:
        return None
    sp = db.get(SellerProfile, offer.seller_profile_id)
    return sp.user_id if sp else None


def assign_reviewer(db: Session, case: OfferReviewCase, assignee: User, member_role: str,
                    assigned_by: User) -> OfferReviewAssignment:
    panel = db.get(ReviewPanel, case.panel_id)
    if panel is None or not panel.is_active:
        raise ValidationError("هیئت داوری این پرونده فعال نیست")
    if active_term(db, panel) is None:
        raise PermissionDenied("دورهٔ فعالیت هیئت تمام شده است؛ تخصیص جدید انجام نمی‌شود")
    # قاعدهٔ تعارض منافع مقدم بر هر چیز است
    seller_uid = _seller_user_id(db, case.offer_id)
    if assignee.id == seller_uid:
        raise ValidationError("ذی‌نفع عرضه نمی‌تواند داور همان عرضه باشد")
    member = _panel_member(db, panel.id, assignee.id)
    if member is None or not member.is_active:
        raise ValidationError("کاربر انتخاب‌شده عضو فعال این هیئت نیست")
    if member.member_role != member_role and member_role != PanelMemberRole.coordinator:
        raise ValidationError(f"نقش عضو با نقش تخصیص هم‌خوان نیست ({member.member_role})")
    if case.panel_id and _open_case_count(db, panel.id) >= panel.max_concurrent_cases:
        raise PermissionDenied("سقف پروندهٔ هم‌زمان هیئت پر است")
    dup = db.query(OfferReviewAssignment).filter(
        OfferReviewAssignment.case_id == case.id,
        OfferReviewAssignment.user_id == assignee.id,
        OfferReviewAssignment.status.in_([AssignmentStatus.pending, AssignmentStatus.completed]),
    ).first()
    if dup is not None:
        raise Conflict("این عضو قبلاً به پرونده تخصیص یافته است")
    a = OfferReviewAssignment(case_id=case.id, user_id=assignee.id, member_role=member_role,
                              assigned_by_id=assigned_by.id, assigned_at=now_utc())
    db.add(a)
    if case.status == OfferCaseStatus.submitted:
        case.status = OfferCaseStatus.assigned
    db.flush()
    audit_service.log_action(db, action="review.case.assign", market_id=case.market_id,
                             actor=assigned_by, entity_type="offer_review_case",
                             entity_id=case.id,
                             after={"assignee_id": assignee.id, "role": member_role})
    return a


def _open_case_count(db: Session, panel_id: int) -> int:
    return db.query(OfferReviewCase).filter(
        OfferReviewCase.panel_id == panel_id,
        OfferReviewCase.status.in_([OfferCaseStatus.submitted, OfferCaseStatus.assigned,
                                    OfferCaseStatus.voting, OfferCaseStatus.awaiting_manager]),
    ).count()


def declare_conflict(db: Session, case: OfferReviewCase, user: User, note: str) -> OfferReviewAssignment:
    """اظهار تعارض پیش از دسترسی عمیق به جزئیات — تخصیص متوقف و جایگزین لازم است."""
    a = db.query(OfferReviewAssignment).filter(
        OfferReviewAssignment.case_id == case.id,
        OfferReviewAssignment.user_id == user.id).first()
    if a is None:
        raise ValidationError("تخصیصی برای شما در این پرونده ثبت نشده است")
    if a.status == AssignmentStatus.completed:
        raise Conflict("پس از ثبت رأی، اظهار تعارض اثری ندارد؛ از مسیر بازبینی مستقل اقدام کنید")
    a.status = AssignmentStatus.conflicted
    a.conflict_declared = True
    a.conflict_note = note
    db.flush()
    audit_service.log_action(db, action="review.case.conflict", market_id=case.market_id,
                             actor=user, entity_type="offer_review_case", entity_id=case.id,
                             after={"note": note})
    return a


def NotFound_assignment():
    raise ValidationError("تخصیصی برای شما در این پرونده ثبت نشده است")


def cast_vote(db: Session, case: OfferReviewCase, user: User, vote: str,
              criteria_results: dict | None = None, comment: str | None = None) -> OfferReviewVote:
    """ثبت رأی مستقل — فقط تخصیص‌یافتهٔ فاقد تعارض، در دورهٔ فعال و پیش از مهلت."""
    if case.status not in (OfferCaseStatus.assigned, OfferCaseStatus.voting):
        raise Conflict("پرونده در مرحلهٔ دریافت رأی نیست")
    a = db.query(OfferReviewAssignment).filter(
        OfferReviewAssignment.case_id == case.id,
        OfferReviewAssignment.user_id == user.id).first()
    if a is None:
        raise PermissionDenied("شما به این پرونده تخصیص نیافته‌اید")
    if a.status == AssignmentStatus.conflicted:
        raise PermissionDenied("با اظهار تعارض منافع، رأی شما در نصاب شمرده نمی‌شود؛ داور جایگزین تخصیص می‌یابد")
    if a.status != AssignmentStatus.pending:
        raise Conflict("برای این تخصیص قبلاً رأی نهایی ثبت شده است")
    seller_uid = _seller_user_id(db, case.offer_id)
    if user.id == seller_uid:
        raise PermissionDenied("ذی‌نفع عرضه حق رأی در همان پرونده را ندارد")
    panel = db.get(ReviewPanel, case.panel_id)
    if panel is None or active_term(db, panel) is None:
        raise PermissionDenied("دورهٔ انتصاب پایان یافته است؛ رأی جدید پذیرفته یا در نصاب شمرده نمی‌شود")
    if case.deadline is not None and now_utc() > case.deadline:
        raise Conflict("مهلت پاسخ گذشته است؛ کمبود داور یا پایان مهلت، تأیید خودکار نمی‌شود")
    if vote not in [v.value for v in ReviewVoteChoice]:
        raise ValidationError("مقدار رأی نامعتبر است")
    rv = db.get(ReviewRubricVersion, case.rubric_version_id) if case.rubric_version_id else None
    if rv is not None and criteria_results:
        valid_keys = {c["key"] for c in rv.criteria}
        unknown = set(criteria_results) - valid_keys
        if unknown:
            raise ValidationError(f"معیارهای ناشناس: {', '.join(sorted(unknown))}")
    v = OfferReviewVote(case_id=case.id, assignment_id=a.id, vote=vote,
                        criteria_results=criteria_results or {}, comment=comment,
                        created_at=now_utc())
    db.add(v)
    a.status = AssignmentStatus.completed
    if case.status == OfferCaseStatus.assigned:
        case.status = OfferCaseStatus.voting
    db.flush()
    audit_service.log_action(db, action="review.case.vote", market_id=case.market_id,
                             actor=user, entity_type="offer_review_case", entity_id=case.id,
                             after={"vote": vote})
    return v


def _valid_votes(db: Session, case: OfferReviewCase) -> list[OfferReviewVote]:
    rows = db.query(OfferReviewVote).filter(OfferReviewVote.case_id == case.id).all()
    out = []
    for v in rows:
        a = db.get(OfferReviewAssignment, v.assignment_id)
        if a is not None and a.status == AssignmentStatus.completed and not a.conflict_declared:
            out.append(v)
    return out


def _blocking_failures(votes: list[OfferReviewVote], rubric: ReviewRubricVersion | None) -> list[str]:
    if rubric is None:
        return []
    blocking = {c["key"] for c in rubric.criteria if c.get("kind") == BLOCKING_KIND}
    failed = []
    for v in votes:
        for key, res in (v.criteria_results or {}).items():
            if key in blocking and res == "fail" and key not in failed:
                failed.append(key)
    return failed


def decide(db: Session, case: OfferReviewCase, decider: User, outcome: str,
           rationale: str | None = None) -> OfferReviewDecision:
    """جمع‌بندی — با کنترل نصاب؛ رأی منفی معتبر یا نبود مدرک الزامی قابل چشم‌پوشی نیست."""
    panel = db.get(ReviewPanel, case.panel_id)
    if panel is None:
        raise ValidationError("هیئت داوری یافت نشد")
    is_coordinator = db.query(ReviewPanelMember).filter(
        ReviewPanelMember.panel_id == panel.id,
        ReviewPanelMember.user_id == decider.id,
        ReviewPanelMember.member_role == PanelMemberRole.coordinator,
        ReviewPanelMember.is_active == True,  # noqa: E712
    ).first() is not None
    if not (is_coordinator or decider.is_super_admin):
        raise PermissionDenied("جمع‌بندی با هماهنگ‌کنندهٔ پرونده است")
    if case.status not in (OfferCaseStatus.assigned, OfferCaseStatus.voting):
        raise Conflict("پرونده در مرحلهٔ تصمیم‌گیری نیست")
    if outcome not in [o.value for o in ReviewOutcome]:
        raise ValidationError("نتیجهٔ نامعتبر است")
    votes = _valid_votes(db, case)
    if outcome != ReviewOutcome.halted and len(votes) < panel.quorum_min_votes:
        raise Conflict(f"نصاب تأمین نشده است؛ حداقل {panel.quorum_min_votes} رأی معتبر لازم است")
    rubric = db.get(ReviewRubricVersion, case.rubric_version_id) if case.rubric_version_id else None
    failed_blocking = _blocking_failures(votes, rubric)
    if outcome in (ReviewOutcome.accepted, ReviewOutcome.conditional) and failed_blocking:
        raise ValidationError(
            "معیار الزامی ایمنی تأیید نشده است؛ قیمت جذاب یا تأیید مدیر این مانع را برنمی‌دارد",
            details={"failed": failed_blocking})
    d = OfferReviewDecision(case_id=case.id, outcome=outcome, quorum_required=panel.quorum_min_votes,
                            quorum_valid=len(votes), rationale=rationale,
                            rubric_version_id=case.rubric_version_id,
                            decided_by_id=decider.id, decided_at=now_utc())
    db.add(d)
    case.decided_at = now_utc()
    case.decision_note = rationale
    if outcome in (ReviewOutcome.accepted, ReviewOutcome.conditional):
        if panel.decision_mode == PanelDecisionMode.manager_final:
            case.status = OfferCaseStatus.awaiting_manager
            case.manager_approval = "pending"
        else:
            _finalize(db, case)
    elif outcome == ReviewOutcome.revise:
        case.status = OfferCaseStatus.returned
        case.summary = {"outcome": outcome, "blocking_failed": failed_blocking,
                        "votes": [{"vote": v.vote, "criteria": v.criteria_results,
                                   "comment": v.comment} for v in votes]}
        _notify_seller(db, case, "درخواست اصلاح عرضه",
                       "هیئت بررسی، اصلاح مشخصی را لازم دانست؛ جزئیات و مهلت در پرونده ثبت شده است.")
    elif outcome == ReviewOutcome.halted:
        case.status = OfferCaseStatus.halted
        case.summary = {"outcome": outcome, "blocking_failed": failed_blocking}
        _notify_seller(db, case, "توقف بررسی عرضه",
                       "عرضه تا تعیین تکلیف منتشر نمی‌شود؛ دلیل مستند در پرونده ثبت شده است.")
    else:  # rejected
        case.status = OfferCaseStatus.decided
        case.summary = {"outcome": outcome, "blocking_failed": failed_blocking,
                        "votes": [{"vote": v.vote, "criteria": v.criteria_results,
                                   "comment": v.comment} for v in votes]}
        _notify_seller(db, case, "عدم پذیرش عرضه",
                       "عرضه با دلیل روشن پذیرفته نشد؛ اصلاحات لازم و مسیر اعتراض در پرونده اعلام شده است.")
    db.flush()
    audit_service.log_action(db, action="review.case.decide", market_id=case.market_id,
                             actor=decider, entity_type="offer_review_case", entity_id=case.id,
                             after={"outcome": outcome, "quorum_valid": len(votes)})
    return d


def _finalize(db: Session, case: OfferReviewCase) -> None:
    case.status = OfferCaseStatus.finalized
    case.finalized_at = now_utc()
    decision = db.query(OfferReviewDecision).filter(
        OfferReviewDecision.case_id == case.id).order_by(
        OfferReviewDecision.id.desc()).first()
    if decision is not None:
        case.summary = {"outcome": decision.outcome, "quorum_valid": decision.quorum_valid,
                        "rationale": decision.rationale}
    _notify_seller(db, case, "نتیجهٔ بررسی عرضه",
                   "بررسی عرضهٔ شما کامل شد و انتشار همان نسخهٔ تأییدشده مجاز است.")


def manager_approval(db: Session, case: OfferReviewCase, manager: User, approve: bool,
                     note: str | None = None) -> OfferReviewCase:
    """تأیید نهایی مدیر غیرذی‌نفع در روش manager_final — مدیر نظر منفی معتبر را به تأیید تبدیل نمی‌کند."""
    if case.manager_approval is None:
        raise ValidationError("این پرونده در مسیر تأیید نهایی مدیر نیست")
    if case.status != OfferCaseStatus.awaiting_manager:
        raise Conflict("پرونده در انتظار تصمیم مدیر نیست")
    decision = db.query(OfferReviewDecision).filter(
        OfferReviewDecision.case_id == case.id).order_by(OfferReviewDecision.id.desc()).first()
    if decision is not None and decision.outcome in (ReviewOutcome.halted, ReviewOutcome.rejected):
        raise ValidationError("نظر منفی معتبر یا نبود مدرک الزامی با تأیید مدیر به تأیید تبدیل نمی‌شود")
    seller_uid = _seller_user_id(db, case.offer_id)
    if manager.id == seller_uid:
        raise PermissionDenied("مدیر ذی‌نفع نمی‌تواند تأیید نهایی همان عرضه را بدهد")
    case.manager_by_id = manager.id
    case.manager_note = note
    if approve:
        case.manager_approval = "approved"
        _finalize(db, case)
    else:
        case.manager_approval = "returned"
        case.status = OfferCaseStatus.returned
        _notify_seller(db, case, "برگشت پرونده برای اصلاح",
                       "مدیر با ذکر دلیل، پرونده را برای اصلاح برگرداند؛ جزئیات در پرونده ثبت است.")
    audit_service.log_action(db, action="review.case.manager", market_id=case.market_id,
                             actor=manager, entity_type="offer_review_case", entity_id=case.id,
                             after={"approve": approve, "note": note})
    return case


def appeal(db: Session, case: OfferReviewCase, appellant: User, reason: str) -> OfferReviewAppeal:
    """اعتراض به تصمیم عرضه — از اختلاف پس از خرید متمایز است."""
    if case.status not in (OfferCaseStatus.decided, OfferCaseStatus.finalized,
                           OfferCaseStatus.halted):
        raise Conflict("اعتراض فقط پس از تصمیم نهایی امکان دارد")
    seller_uid = _seller_user_id(db, case.offer_id)
    if appellant.id != seller_uid:
        raise PermissionDenied("اعتراض از سوی فروشندهٔ همان عرضه ثبت می‌شود")
    open_a = db.query(OfferReviewAppeal).filter(
        OfferReviewAppeal.case_id == case.id,
        OfferReviewAppeal.status == AppealStatus.open).first()
    if open_a is not None:
        raise Conflict("یک اعتراض باز برای این پرونده وجود دارد")
    ap = OfferReviewAppeal(case_id=case.id, appellant_id=appellant.id, reason=reason)
    db.add(ap)
    prev_status = case.status
    case.status = OfferCaseStatus.appealed
    case.summary = dict(case.summary or {}, prev_status=prev_status)
    db.flush()
    audit_service.log_action(db, action="review.case.appeal", market_id=case.market_id,
                             actor=appellant, entity_type="offer_review_case", entity_id=case.id)
    return ap


def resolve_appeal(db: Session, case: OfferReviewCase, appeal_row: OfferReviewAppeal,
                   resolver: User, resolution: str, overturn: bool) -> OfferReviewAppeal:
    """بازبینی مستقل — تصمیم‌گیرندهٔ اصلی نمی‌تواند تأییدکنندهٔ نهایی همان تغییر باشد."""
    d = db.query(OfferReviewDecision).filter(
        OfferReviewDecision.case_id == case.id).order_by(OfferReviewDecision.id.desc()).first()
    if d is not None and d.decided_by_id == resolver.id:
        raise PermissionDenied("پیشنهاددهندهٔ تصمیم نمی‌تواند بازبین همان تصمیم باشد؛ "
                               "بازبین مستقل یا مدیر غیرتصمیم‌گیرنده رسیدگی می‌کند")
    appeal_row.status = AppealStatus.resolved
    appeal_row.resolution = resolution
    appeal_row.overturned = overturn
    appeal_row.resolved_by_id = resolver.id
    appeal_row.resolved_at = now_utc()
    if overturn:
        if d is not None:
            d.is_overridden = True
        case.status = OfferCaseStatus.returned
        _notify_seller(db, case, "نتیجهٔ بازبینی مستقل",
                       "با بازبینی مستقل، تصمیم قبلی رد شد؛ پرونده برای رسیدگی مجدد باز می‌شود.")
    else:
        case.status = OfferCaseStatus.finalized if case.manager_approval != "pending" \
            else OfferCaseStatus.awaiting_manager
        _notify_seller(db, case, "نتیجهٔ بازبینی مستقل",
                       "با بازبینی مستقل، تصمیم قبلی تأیید شد؛ پرونده بسته است.")
    audit_service.log_action(db, action="review.appeal.resolve", market_id=case.market_id,
                             actor=resolver, entity_type="offer_review_appeal",
                             entity_id=appeal_row.id, after={"overturn": overturn})
    return appeal_row


def _is_admin(db: Session, market_id: int, user: User) -> bool:
    return db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id, RoleAssignment.user_id == user.id,
        RoleAssignment.role == MarketRole.market_admin,
        RoleAssignment.is_active == True,  # noqa: E712
    ).first() is not None or user.is_super_admin


def publish_gate(db: Session, offer: Offer) -> None:
    """کنترل نهایی شرایط انتشار — عرضهٔ موجود ناگهان وارد داوری گروهی نمی‌شود.

    بدون پرونده = مسیر سادهٔ فعلی؛ پروندهٔ باز/ردشده/متوقف = انتشار مسدود؛
    پذیرش برای نسخهٔ قدیمی با تغییر مؤثرِ جدید = بررسی مجدد لازم.
    """
    cases = db.query(OfferReviewCase).filter(OfferReviewCase.offer_id == offer.id).all()
    if not cases:
        return  # بررسی ساده — همان تأیید فعلی مدیر
    current_hash = subject_hash(offer)
    matching = [c for c in cases if c.subject_hash == current_hash]
    if not matching:
        raise Conflict("این عرضه قبلاً وارد داوری ساختاریافته شده است؛ تغییر مؤثرِ جدید "
                       "نیازمند بررسی مجدد است — پروندهٔ جدید برای همین نسخه ثبت کنید")
    latest = max(matching, key=lambda c: c.id)
    if latest.status in (OfferCaseStatus.submitted, OfferCaseStatus.assigned,
                         OfferCaseStatus.voting, OfferCaseStatus.appealed):
        raise Conflict("پروندهٔ بررسی این نسخه باز است؛ انتشار پس از تصمیم مستند انجام می‌شود")
    if latest.status == OfferCaseStatus.awaiting_manager:
        raise Conflict("توصیهٔ هیئت مثبت است؛ انتشار پس از تأیید نهایی مدیر غیرذی‌نفع انجام می‌شود")
    if latest.status == OfferCaseStatus.returned:
        raise Conflict("پرونده برای اصلاح برگشته است؛ پس از اصلاح، پروندهٔ جدید ثبت کنید")
    if latest.status in (OfferCaseStatus.halted,):
        raise PermissionDenied("تصمیم داوری اجازهٔ انتشار نمی‌دهد؛ عدم انتشار تا تعیین تکلیف")
    if latest.status == OfferCaseStatus.decided:
        d = db.query(OfferReviewDecision).filter(
            OfferReviewDecision.case_id == latest.id).order_by(
            OfferReviewDecision.id.desc()).first()
        if d is not None and d.outcome == ReviewOutcome.rejected and not d.is_overridden:
            raise PermissionDenied("تصمیم هیئت، عدم پذیرش این نسخه است؛ مسیر اعتراض در پرونده باز است")


def case_view(db: Session, case: OfferReviewCase) -> dict:
    """دادهٔ لازم برای وظیفهٔ همان فرد — بدون کیف پول، تاریخچهٔ خرید یا مدارک سایر ساکنان."""
    panel = db.get(ReviewPanel, case.panel_id)
    rubric = db.get(ReviewRubricVersion, case.rubric_version_id) if case.rubric_version_id else None
    assignments = db.query(OfferReviewAssignment).filter(
        OfferReviewAssignment.case_id == case.id).all()
    votes = db.query(OfferReviewVote).filter(OfferReviewVote.case_id == case.id).all()
    decisions = db.query(OfferReviewDecision).filter(OfferReviewDecision.case_id == case.id).all()
    appeals = db.query(OfferReviewAppeal).filter(OfferReviewAppeal.case_id == case.id).all()
    from app.api.v1.serializers import iso
    return {
        "id": case.id, "offer_id": case.offer_id, "market_id": case.market_id,
        "path": case.path, "status": case.status,
        "panel": {"id": panel.id, "title": panel.title,
                  "decision_mode": panel.decision_mode,
                  "quorum_min_votes": panel.quorum_min_votes} if panel else None,
        "rubric": {"version_no": rubric.version_no, "criteria": rubric.criteria} if rubric else None,
        "deadline": iso(case.deadline),
        "summary": case.summary,
        "decision_note": case.decision_note,
        "manager_approval": case.manager_approval,
        "manager_note": case.manager_note,
        "assignments": [{"id": a.id, "user_id": a.user_id, "member_role": a.member_role,
                         "status": a.status, "conflict_declared": a.conflict_declared,
                         "conflict_note": a.conflict_note if a.conflict_declared else None}
                        for a in assignments],
        "votes": [{"vote": v.vote, "criteria_results": v.criteria_results, "comment": v.comment,
                   "assignment_id": v.assignment_id} for v in votes],
        "decisions": [{"outcome": d.outcome, "quorum_valid": d.quorum_valid,
                       "quorum_required": d.quorum_required, "rationale": d.rationale,
                       "is_overridden": d.is_overridden} for d in decisions],
        "appeals": [{"id": ap.id, "status": ap.status, "reason": ap.reason,
                     "resolution": ap.resolution, "overturned": ap.overturned} for ap in appeals],
    }


def seller_status_view(db: Session, offer: Offer) -> dict:
    """آنچه فروشنده می‌بیند: وضعیت، معیارها، دلیل روشن، اصلاحات، مهلت و مسیر اعتراض."""
    cases = db.query(OfferReviewCase).filter(
        OfferReviewCase.offer_id == offer.id).order_by(OfferReviewCase.id.desc()).all()
    from app.api.v1.serializers import iso
    items = []
    for c in cases:
        rubric = db.get(ReviewRubricVersion, c.rubric_version_id) if c.rubric_version_id else None
        items.append({
            "id": c.id, "status": c.status, "path": c.path,
            "deadline": iso(c.deadline), "summary": c.summary,
            "decision_note": c.decision_note, "manager_approval": c.manager_approval,
            "manager_note": c.manager_note,
            "criteria": [{"key": x["key"], "title": x["title"], "kind": x.get("kind")}
                         for x in (rubric.criteria if rubric else [])],
        })
    return {"offer_id": offer.id, "cases": items}


def _notify_seller(db: Session, case: OfferReviewCase, title: str, body: str) -> None:
    seller_uid = _seller_user_id(db, case.offer_id)
    if seller_uid:
        notification_service.notify(db, seller_uid, type=f"review.case.{case.status}",
                                    title=title, body=body, market_id=case.market_id)
