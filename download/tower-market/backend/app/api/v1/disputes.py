"""مرکز اختلاف — ثبت پرونده در تمام مراحل، رسیدگی مستقل، اعتراض و بررسی مرحلهٔ دوم."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.serializers import iso
from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member
from app.core.errors import NotFound, PermissionDenied
from app.models import DisputeCase, User
from app.services import dispute_case_service

router = APIRouter(tags=["disputes"])


class CaseIn(BaseModel):
    category: str
    title: str
    description: str | None = None
    order_id: int | None = None
    seller_order_id: int | None = None
    against_seller_profile_id: int | None = None
    against_user_id: int | None = None
    priority: str = "normal"


@router.get("/me/dispute-cases")
def my_cases(db: Session = Depends(get_db), user: CurrentUser = None):
    rows = db.query(DisputeCase).filter(
        (DisputeCase.raised_by_id == user.id) | (DisputeCase.against_user_id == user.id)
    ).order_by(DisputeCase.id.desc()).all()
    return {"items": [{"id": c.id, "case_number": c.case_number, "market_id": c.market_id,
                       "category": c.category, "status": c.status, "title": c.title,
                       "response_deadline": iso(c.response_deadline),
                       "order_id": c.order_id} for c in rows]}


@router.get("/markets/{market_id}/dispute-cases")
def list_cases(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    dispute_case_service.require_case_officer(db, market_id, user)
    rows = db.query(DisputeCase).filter(
        DisputeCase.market_id == market_id).order_by(DisputeCase.id.desc()).all()
    return {"items": [{"id": c.id, "case_number": c.case_number, "category": c.category,
                       "priority": c.priority, "status": c.status, "title": c.title,
                       "response_deadline": iso(c.response_deadline), "order_id": c.order_id,
                       "raised_by_id": c.raised_by_id, "against_user_id": c.against_user_id}
                      for c in rows]}


@router.post("/markets/{market_id}/dispute-cases")
def create_case(market_id: int, payload: CaseIn, db: Session = Depends(get_db),
                user: CurrentUser = None):
    """ثبت پرونده در هر مرحله — با یا بدون سفارش؛ گزارش رفتاری/حریم/مدیریتی برای همهٔ نقش‌ها."""
    require_active_member(market_id=market_id, db=db, user=user)
    if payload.order_id:
        from app.models import Order
        o = db.get(Order, payload.order_id)
        if o is None or o.market_id != market_id:
            raise NotFound("سفارش در این بازار یافت نشد")
        if o.buyer_id != user.id and payload.category not in {"management", "privacy", "abuse"}:
            raise PermissionDenied("فقط خریدار یا گزارش مدیریتی/حریم/سوءاستفاده می‌تواند سفارش دیگری را پیوست کند")
    case = dispute_case_service.create_case(
        db, market_id, user, category=payload.category, title=payload.title,
        description=payload.description, order_id=payload.order_id,
        seller_order_id=payload.seller_order_id, against_user_id=payload.against_user_id,
        against_seller_profile_id=payload.against_seller_profile_id,
        priority=payload.priority)
    db.commit()
    return {"id": case.id, "case_number": case.case_number, "status": case.status,
            "response_deadline": iso(case.response_deadline)}


@router.get("/dispute-cases/{case_id}")
def case_detail(case_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    case = db.get(DisputeCase, case_id)
    if case is None:
        raise NotFound("پرونده یافت نشد")
    return dispute_case_service.case_view(db, case, user)


class EvidenceIn(BaseModel):
    body: str
    kind: str = "message"
    is_confidential: bool = False


@router.post("/dispute-cases/{case_id}/evidence")
def add_evidence(case_id: int, payload: EvidenceIn, db: Session = Depends(get_db),
                 user: CurrentUser = None):
    case = db.get(DisputeCase, case_id)
    if case is None:
        raise NotFound("پرونده یافت نشد")
    ev = dispute_case_service.add_evidence(db, case, user, body=payload.body,
                                           kind=payload.kind,
                                           is_confidential=payload.is_confidential)
    db.commit()
    return {"id": ev.id, "created_at": iso(ev.created_at)}


class AssignIn(BaseModel):
    assignee_id: int
    declared_conflict: bool = False
    conflict_note: str | None = None


@router.post("/dispute-cases/{case_id}/assign")
def assign_case(case_id: int, payload: AssignIn, db: Session = Depends(get_db),
                user: CurrentUser = None):
    case = db.get(DisputeCase, case_id)
    if case is None:
        raise NotFound("پرونده یافت نشد")
    assignee = db.get(User, payload.assignee_id)
    if assignee is None:
        raise NotFound("رسیدگی‌کننده یافت نشد")
    ca = dispute_case_service.assign(db, case, assignee, user,
                                     declared_conflict=payload.declared_conflict,
                                     conflict_note=payload.conflict_note)
    db.commit()
    return {"id": ca.id, "assignee_id": ca.assignee_id, "status": case.status}


class DecideIn(BaseModel):
    decision: str
    rationale: str
    policy_basis: str | None = None
    refund_rials: int = Field(default=0, ge=0)
    proposed_settlement: str | None = None


@router.post("/dispute-cases/{case_id}/decide")
def decide_case(case_id: int, payload: DecideIn, db: Session = Depends(get_db),
                user: CurrentUser = None):
    case = db.get(DisputeCase, case_id)
    if case is None:
        raise NotFound("پرونده یافت نشد")
    d = dispute_case_service.decide(db, case, user, decision=payload.decision,
                                    rationale=payload.rationale,
                                    policy_basis=payload.policy_basis,
                                    refund_rials=payload.refund_rials,
                                    proposed_settlement=payload.proposed_settlement)
    db.commit()
    return {"id": d.id, "decision": d.decision, "refund_rials": d.refund_rials,
            "status": case.status}


class AppealIn(BaseModel):
    body: str


@router.post("/dispute-cases/{case_id}/appeal")
def appeal_case(case_id: int, payload: AppealIn, db: Session = Depends(get_db),
                user: CurrentUser = None):
    case = db.get(DisputeCase, case_id)
    if case is None:
        raise NotFound("پرونده یافت نشد")
    ap = dispute_case_service.appeal(db, case, user, body=payload.body)
    db.commit()
    return {"id": ap.id, "status": ap.status, "case_status": case.status}


class AppealReviewIn(BaseModel):
    uphold: bool
    review_note: str


@router.post("/dispute-cases/{case_id}/appeals/{appeal_id}/review")
def review_appeal(case_id: int, appeal_id: int, payload: AppealReviewIn,
                  db: Session = Depends(get_db), user: CurrentUser = None):
    case = db.get(DisputeCase, case_id)
    if case is None:
        raise NotFound("پرونده یافت نشد")
    from app.models import CaseAppeal
    ap = db.get(CaseAppeal, appeal_id)
    if ap is None or ap.case_id != case.id:
        raise NotFound("اعتراض یافت نشد")
    dispute_case_service.review_appeal(db, case, user, ap, uphold=payload.uphold,
                                       review_note=payload.review_note)
    db.commit()
    return {"id": ap.id, "status": ap.status, "case_status": case.status}


@router.post("/dispute-cases/{case_id}/close")
def close_case(case_id: int, payload: dict, db: Session = Depends(get_db),
               user: CurrentUser = None):
    case = db.get(DisputeCase, case_id)
    if case is None:
        raise NotFound("پرونده یافت نشد")
    dispute_case_service.close(db, case, user, outcome_note=payload.get("outcome_note", ""))
    db.commit()
    return {"id": case.id, "status": case.status}
