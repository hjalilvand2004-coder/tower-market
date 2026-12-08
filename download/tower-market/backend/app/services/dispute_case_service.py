"""ماژول مستقل رسیدگی به اختلاف — چرخهٔ کامل پرونده با تخصیص فاقد تعارض منافع،
مدارک، تصمیم مستند با دلیل و مبنای مقرراتی، اعتراض و بررسی مستقل مرحلهٔ دوم.

قاعدهٔ طلایی: هیچ شخصی دربارهٔ پرونده‌ای که در آن ذی‌نفع است تصمیم نهایی نمی‌گیرد؛
سامانه تعارض مدیر/رسیدگی‌کننده را تشخیص می‌دهد و اظهار تعارض برای موارد غیرقابل‌تشخیص الزامی است.
"""
from datetime import timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (
    CaseAppeal, CaseAssignment, CaseCategory, CaseDecision, CaseEvidence, CasePriority,
    CaseStatus, ConflictDeclaration, DisputeCase, LedgerAccount, Order, PolicyVersion,
    RoleAssignment, SellerProfile, User,
)
from app.services import audit_service, governance_service, notification_service

RESOLVER_ROLE = "dispute_resolver"
AUDITOR_ROLE = "auditor"


def _has_market_role(db: Session, market_id: int, user: User, role: str) -> bool:
    if user.is_super_admin:
        return True
    return db.query(RoleAssignment).filter(
        RoleAssignment.market_id == market_id,
        RoleAssignment.user_id == user.id,
        RoleAssignment.role == role,
        RoleAssignment.is_active == True,  # noqa: E712
    ).first() is not None


def require_case_officer(db: Session, market_id: int, user: User) -> None:
    """رسیدگی‌کننده، ناظر یا مدیر — اما همان پرونده را پایین‌تر کنترل تعارض می‌کنیم."""
    if _has_market_role(db, market_id, user, RESOLVER_ROLE):
        return
    if _has_market_role(db, market_id, user, AUDITOR_ROLE):
        return
    from app.models import MarketRole
    if _has_market_role(db, market_id, user, MarketRole.market_admin):
        return
    raise PermissionDenied("این عملیات نیازمند نقش رسیدگی‌کنندهٔ اختلاف، ناظر یا مدیر برج است")


def conflict_of_interest(db: Session, case: DisputeCase, user: User) -> str | None:
    """تشخیص تعارض منافع — متن دلیل برمی‌گرداند یا None.
    مدیر از تصمیم دربارهٔ پروندهٔ مربوط به خرید/فروش خودش، فروشگاه تحت کنترلش،
    تأمین‌کنندهٔ ذی‌نفعش یا پرونده‌ای که خودش طرف آن است منع می‌شود."""
    if case.raised_by_id == user.id:
        return "شما طرف ثبت‌کنندهٔ این پرونده هستید"
    if case.against_user_id == user.id:
        return "شما طرف مقابل این پرونده هستید"
    if case.order_id is not None:
        order = db.get(Order, case.order_id)
        if order is not None and order.buyer_id == user.id:
            return "سفارش موضوع پرونده متعلق به خرید خود شماست"
    if case.against_seller_profile_id:
        sp = db.get(SellerProfile, case.against_seller_profile_id)
        if sp is not None and sp.user_id == user.id:
            return "فروشگاه تحت کنترل شما طرف این پرونده است"
    declared = db.query(ConflictDeclaration).filter(
        ConflictDeclaration.declarant_id == user.id,
        ConflictDeclaration.scope == "case",
        ConflictDeclaration.target_ref == case.case_number).first()
    if declared is not None:
        return "اظهار تعارض منافع ثبت‌شدهٔ شما برای این پرونده موجود است"
    return None


def create_case(db: Session, market_id: int, raiser: User, *, category: str, title: str,
                description: str | None, order_id: int | None = None,
                seller_order_id: int | None = None, against_user_id: int | None = None,
                against_seller_profile_id: int | None = None,
                priority: str = CasePriority.normal) -> DisputeCase:
    """ثبت پرونده در تمام مراحل — با یا بدون سفارش (گزارش رفتاری/حریم/مدیریتی بدون سفارش)."""
    if category not in {c.value for c in CaseCategory}:
        raise ValidationError("دستهٔ پرونده نامعتبر است")
    if not title or len(title.strip()) < 3:
        raise ValidationError("عنوان پرونده را وارد کنید")
    if against_seller_profile_id and against_user_id is None:
        sp = db.get(SellerProfile, against_seller_profile_id)
        if sp is not None:
            against_user_id = sp.user_id
    policy = governance_service.active_policy(db, market_id, "conduct")
    sla_hours = governance_service.CASE_SLA_HOURS.get(category, 48)
    seq = db.query(DisputeCase).filter(DisputeCase.market_id == market_id).count() + 1
    case = DisputeCase(
        market_id=market_id, case_number=f"CASE-{seq:04d}", raised_by_id=raiser.id,
        against_user_id=against_user_id, against_seller_profile_id=against_seller_profile_id,
        order_id=order_id, seller_order_id=seller_order_id, category=category,
        priority=priority, title=title.strip(), description=(description or "").strip() or None,
        policy_version_id=policy.id if policy else None,
        response_deadline=now_utc() + timedelta(hours=sla_hours),
    )
    db.add(case)
    db.flush()
    audit_service.log_action(db, action="case.create", market_id=market_id, actor=raiser,
                             entity_type="dispute_case", entity_id=case.id,
                             after={"category": category})
    return case


def assign(db: Session, case: DisputeCase, assignee: User, assigned_by: User,
           *, declared_conflict: bool = False, conflict_note: str | None = None) -> CaseAssignment:
    """تخصیص به رسیدگی‌کنندهٔ فاقد تعارض — تعارض تشخیصی و اظهاری هر دو مسدودکننده است."""
    require_case_officer(db, case.market_id, assigned_by)
    reason = conflict_of_interest(db, case, assignee)
    if reason and not declared_conflict:
        raise Conflict(f"تعارض منافع: {reason}")
    if reason and declared_conflict and not conflict_note:
        raise ValidationError("برای تخصیص با تعارض اظهاری، توضیح و کنترل جایگزین الزامی است")
    # یک تخصیص فعال در هر لحظه
    active = db.query(CaseAssignment).filter(
        CaseAssignment.case_id == case.id, CaseAssignment.released_at.is_(None)).first()
    if active is not None:
        active.released_at = now_utc()
    ca = CaseAssignment(case_id=case.id, assignee_id=assignee.id, declared_conflict=declared_conflict,
                        conflict_note=conflict_note, assigned_by_id=assigned_by.id)
    db.add(ca)
    case.status = CaseStatus.assigned
    if case.against_user_id:
        notification_service.notify(db, case.against_user_id, type="case.assigned",
                                    market_id=case.market_id, title="پروندهٔ اختلاف به رسیدگی‌کننده تخصیص یافت",
                                    body="پاسخ و مدارک خود را در مهلت مقرر ثبت کنید.")
    db.flush()
    audit_service.log_action(db, action="case.assign", market_id=case.market_id, actor=assigned_by,
                             entity_type="dispute_case", entity_id=case.id,
                             after={"assignee": assignee.id, "declared": declared_conflict})
    return ca


def add_evidence(db: Session, case: DisputeCase, author: User, *, body: str,
                 kind: str = "message", is_confidential: bool = False) -> CaseEvidence:
    """ادعا/پاسخ/مدارک طرفین — فقط طرفین و رسیدگی‌کننده و ناظر."""
    is_party = author.id in (case.raised_by_id, case.against_user_id) if case.against_user_id \
        else author.id == case.raised_by_id
    if not is_party:
        require_case_officer(db, case.market_id, author)
        author_role_label = "resolver"
    else:
        author_role_label = "complainant" if author.id == case.raised_by_id else "respondent"
    if not body or not body.strip():
        raise ValidationError("متن خالی است")
    ev = CaseEvidence(case_id=case.id, author_id=author.id, author_role_label=author_role_label,
                      kind=kind, body=body.strip(), is_confidential=bool(is_confidential))
    db.add(ev)
    if case.status in (CaseStatus.submitted, CaseStatus.triaged, CaseStatus.assigned):
        case.status = CaseStatus.awaiting_response
    db.flush()
    return ev


def decide(db: Session, case: DisputeCase, maker: User, *, decision: str, rationale: str,
           policy_basis: str | None = None, refund_rials: int = 0,
           proposed_settlement: str | None = None) -> CaseDecision:
    """تصمیم مستند با دلیل و مبنای مقرراتی — پس از کنترل تعارض منافع تصمیم‌گیرنده."""
    require_case_officer(db, case.market_id, maker)
    reason = conflict_of_interest(db, case, maker)
    if reason:
        raise Conflict(f"شما نمی‌توانید دربارهٔ این پرونده تصمیم بگیرید — {reason}")
    if case.status == CaseStatus.closed:
        raise Conflict("پرونده بسته شده است")
    if not rationale or len(rationale.strip()) < 10:
        raise ValidationError("توضیح تصمیم (دلیل) الزامی است — تصمیم بدون دلیل معتبر نیست")
    if decision not in {"favor_complainant", "favor_respondent", "partial", "dismissed"}:
        raise ValidationError("نوع تصمیم نامعتبر است")
    d = CaseDecision(case_id=case.id, decision_maker_id=maker.id, decision=decision,
                     rationale=rationale.strip(), policy_basis=policy_basis,
                     refund_rials=max(0, int(refund_rials or 0)),
                     proposed_settlement=proposed_settlement)
    db.add(d)
    case.status = CaseStatus.decided
    if d.refund_rials > 0:
        _execute_refund(db, case, d, maker)
    for uid in {case.raised_by_id, case.against_user_id}:
        if uid:
            notification_service.notify(db, uid, type="case.decided", market_id=case.market_id,
                                        title="تصمیم پروندهٔ اختلاف ثبت شد",
                                        body="برای مشاهدهٔ تصمیم و مسیر اعتراض به مرکز اختلاف مراجعه کنید.")
    db.flush()
    audit_service.log_action(db, action="case.decide", market_id=case.market_id, actor=maker,
                             entity_type="dispute_case", entity_id=case.id,
                             after={"decision": decision, "refund": d.refund_rials})
    return d


def _execute_refund(db: Session, case: DisputeCase, decision: CaseDecision, actor: User) -> None:
    """اجرای بازپرداخت مصوب: ثبت بازپرداخت + دو ثبت دفتر (escrow → buyer_funds)."""
    from app.models import Order, Payment, PaymentStatus, Refund, RefundStatus
    case.refund_rials = decision.refund_rials
    if case.order_id is None:
        return
    payment = db.query(Payment).filter(Payment.order_id == case.order_id,
                                       Payment.status == PaymentStatus.success).first()
    if payment is None:
        return
    db.add(Refund(payment_id=payment.id, seller_order_id=case.seller_order_id,
                  amount_rials=decision.refund_rials,
                  reason=f"بازپرداخت مصوب پروندهٔ {case.case_number}",
                  status=RefundStatus.refunded, processed_at=now_utc(), created_by_id=actor.id))
    if payment.status == PaymentStatus.success and decision.refund_rials >= payment.amount_rials:
        payment.status = PaymentStatus.refunded
    else:
        payment.status = PaymentStatus.partially_refunded
    g = f"case:{case.case_number}"
    governance_service.post_entry(db, case.market_id, group=g, from_account=LedgerAccount.escrow,
                                  to_account=LedgerAccount.buyer_funds, amount=decision.refund_rials,
                                  note=f"بازپرداخت پروندهٔ {case.case_number}",
                                  entity_type="dispute_case", entity_id=case.id, actor_id=actor.id)


def appeal(db: Session, case: DisputeCase, appealant: User, *, body: str) -> CaseAppeal:
    """اعتراض به تصمیم — توسط هر یک از طرفین؛ بررسی توسط مرجع مستقل مرحلهٔ دوم (ناظر)."""
    if case.status != CaseStatus.decided:
        raise Conflict("امکان اعتراض فقط پس از تصمیم وجود دارد")
    if appealant.id not in (case.raised_by_id, case.against_user_id or appealant.id):
        raise PermissionDenied("فقط طرفین پرونده امکان اعتراض دارند")
    if not body or len(body.strip()) < 10:
        raise ValidationError("شرح اعتراض الزامی است")
    decision = db.query(CaseDecision).filter(CaseDecision.case_id == case.id).order_by(
        CaseDecision.created_at.desc()).first()
    if decision is None:
        raise NotFound("تصمیمی برای اعتراض یافت نشد")
    ap = CaseAppeal(case_id=case.id, appealant_id=appealant.id, decision_id=decision.id,
                    body=body.strip())
    db.add(ap)
    case.status = CaseStatus.appealed
    db.flush()
    audit_service.log_action(db, action="case.appeal", market_id=case.market_id, actor=appealant,
                             entity_type="dispute_case", entity_id=case.id)
    return ap


def review_appeal(db: Session, case: DisputeCase, reviewer: User, appeal: CaseAppeal, *,
                  uphold: bool, review_note: str) -> CaseAppeal:
    """بررسی مستقل اعتراض توسط ناظر — تصمیم مرحلهٔ دوم نهایی است."""
    if not _has_market_role(db, case.market_id, reviewer, AUDITOR_ROLE):
        raise PermissionDenied("بررسی اعتراض نیازمند نقش ناظر (بازرس) است")
    if conflict_of_interest(db, case, reviewer):
        raise Conflict("ناظرِ دارای تعارض منافع نمی‌تواند اعتراض را بررسی کند")
    appeal.status = "upheld" if uphold else "overturned"
    appeal.reviewer_id = reviewer.id
    appeal.review_note = review_note
    appeal.reviewed_at = now_utc()
    case.status = CaseStatus.closed
    case.final_verdict = True
    case.closed_at = now_utc()
    case.closed_by_id = reviewer.id
    case.outcome_note = review_note
    db.flush()
    audit_service.log_action(db, action="case.appeal_review", market_id=case.market_id,
                             actor=reviewer, entity_type="dispute_case", entity_id=case.id,
                             after={"result": appeal.status})
    return appeal


def close(db: Session, case: DisputeCase, closer: User, *, outcome_note: str) -> DisputeCase:
    require_case_officer(db, case.market_id, closer)
    if conflict_of_interest(db, case, closer):
        raise Conflict("بستن پرونده توسط ذی‌نفع مجاز نیست")
    case.status = CaseStatus.closed
    case.outcome_note = outcome_note
    case.closed_at = now_utc()
    case.closed_by_id = closer.id
    db.flush()
    audit_service.log_action(db, action="case.close", market_id=case.market_id, actor=closer,
                             entity_type="dispute_case", entity_id=case.id)
    return case


def case_view(db: Session, case: DisputeCase, viewer: User) -> dict[str, Any]:
    """نمای پرونده برای طرفین و رسیدگی‌کننده — زمان‌بندی با حذف اطلاعات محرمانه."""
    is_party = viewer.id == case.raised_by_id or (
        case.against_user_id is not None and viewer.id == case.against_user_id)
    officer = not is_party
    if not is_party:
        require_case_officer(db, case.market_id, viewer)
        governance_service.log_sensitive_access(db, viewer, case.market_id, "dispute_case", case.id,
                                                reason="مشاهدهٔ پروندهٔ اختلاف در جریان رسیدگی")
    evidence = db.query(CaseEvidence).filter(CaseEvidence.case_id == case.id).order_by(
        CaseEvidence.created_at).all()
    visible = []
    for ev in evidence:
        if ev.is_confidential and is_party:
            visible.append({"id": ev.id, "created_at": ev.created_at,
                            "author_role": ev.author_role_label, "kind": ev.kind,
                            "body": "«مدرک محرمانه — فقط برای رسیدگی‌کننده»"})
        else:
            visible.append({"id": ev.id, "created_at": ev.created_at,
                            "author_role": ev.author_role_label, "kind": ev.kind, "body": ev.body})
    assignments = db.query(CaseAssignment).filter(CaseAssignment.case_id == case.id).all()
    decisions = db.query(CaseDecision).filter(CaseDecision.case_id == case.id).all()
    appeals = db.query(CaseAppeal).filter(CaseAppeal.case_id == case.id).all()
    return {
        "id": case.id, "case_number": case.case_number, "market_id": case.market_id,
        "category": case.category, "priority": case.priority, "title": case.title,
        "status": case.status, "order_id": case.order_id,
        "seller_order_id": case.seller_order_id,
        "response_deadline": case.response_deadline,
        "is_complainant": viewer.id == case.raised_by_id,
        "evidence": visible,
        "assignments": [{"assignee_id": a.assignee_id, "declared_conflict": a.declared_conflict,
                         "assigned_at": a.assigned_at, "released_at": a.released_at}
                        for a in assignments],
        "decisions": [{"decision": d.decision, "rationale": d.rationale,
                       "policy_basis": d.policy_basis, "refund_rials": d.refund_rials,
                       "proposed_settlement": d.proposed_settlement, "created_at": d.created_at}
                      for d in decisions],
        "appeals": [{"body": a.body, "status": a.status, "review_note": a.review_note,
                     "created_at": a.created_at} for a in appeals],
        "refund_rials": case.refund_rials, "outcome_note": case.outcome_note,
        "final_verdict": case.final_verdict, "can_appeal": is_party and case.status == CaseStatus.decided,
    }


def declare_conflict(db: Session, market_id: int, declarant: User, *, scope: str,
                     target_ref: str | None, note: str | None) -> ConflictDeclaration:
    """اظهار تعارض منافع — برای روابطی که سامانه نمی‌تواند تشخیص دهد."""
    if scope not in {"supplier", "case", "user", "offer"}:
        raise ValidationError("دامنهٔ تعارض نامعتبر است")
    d = ConflictDeclaration(market_id=market_id, declarant_id=declarant.id, scope=scope,
                            target_ref=target_ref, note=note)
    db.add(d)
    db.flush()
    audit_service.log_action(db, action="conflict.declare", market_id=market_id, actor=declarant,
                             entity_type="conflict_declaration", entity_id=d.id,
                             after={"scope": scope, "target": target_ref})
    return d
