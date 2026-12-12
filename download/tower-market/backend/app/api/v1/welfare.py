"""مرکز رفاه و خرید تجمیعی برج — کمپین، استعلام رقابتی، تعهد ساکنان و دریافت/تخصیص."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member
from app.core.errors import NotFound
from app.models import CampaignCommitment, SupplierQuote, WelfareCampaign
from app.services import feature_service, welfare_service

router = APIRouter(tags=["welfare"])


@router.get("/markets/{market_id}/welfare-campaigns")
def list_campaigns(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    rows = db.query(WelfareCampaign).filter(
        WelfareCampaign.market_id == market_id).order_by(WelfareCampaign.id.desc()).all()
    items = []
    for c in rows:
        qc = db.query(SupplierQuote).filter(SupplierQuote.campaign_id == c.id).count()
        item = welfare_service.campaign_public_view(c, qc)
        mine = db.query(CampaignCommitment).filter(
            CampaignCommitment.campaign_id == c.id,
            CampaignCommitment.user_id == user.id).first()
        item["my_commitment"] = {"qty": mine.qty, "paid": mine.paid, "refunded": mine.refunded,
                                 "allocated_batch_ref": mine.allocated_batch_ref} if mine else None
        items.append(item)
    return {"items": items}


@router.get("/markets/{market_id}/welfare-campaigns/{cid}")
def campaign_detail(market_id: int, cid: int, db: Session = Depends(get_db),
                    user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    c = db.get(WelfareCampaign, cid)
    if c is None or c.market_id != market_id:
        raise NotFound("کمپین یافت نشد")
    view = welfare_service.campaign_public_view(c)
    mine = db.query(CampaignCommitment).filter(
        CampaignCommitment.campaign_id == c.id, CampaignCommitment.user_id == user.id).first()
    view["my_commitment"] = {"qty": mine.qty, "paid": mine.paid} if mine else None
    return view


class CampaignIn(BaseModel):
    title: str
    model: str = "pre_order"
    min_quota: int = Field(gt=0)
    unit_price_rials: int = Field(gt=0)
    description: str | None = None
    max_qty: int | None = None
    deadline_hours: int = 72
    tower_fee_rials: int = 0
    delivery_fee_rials: int = 0
    cancel_refund_policy: str | None = None
    quality_terms: str | None = None
    price_change_policy: str | None = None
    shortage_policy: str | None = None
    benefit_note: str | None = None


@router.post("/markets/{market_id}/welfare-campaigns")
def create_campaign(market_id: int, payload: CampaignIn, db: Session = Depends(get_db),
                    user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    feature_service.assert_op_allowed(
        db, market_id, "groupbuy.create_campaign",
        role=feature_service.user_market_role(db, market_id, user))
    c = welfare_service.create_campaign(db, market_id, user, title=payload.title,
                                        model=payload.model, min_quota=payload.min_quota,
                                        unit_price_rials=payload.unit_price_rials,
                                        description=payload.description, max_qty=payload.max_qty,
                                        deadline_hours=payload.deadline_hours,
                                        tower_fee_rials=payload.tower_fee_rials,
                                        delivery_fee_rials=payload.delivery_fee_rials,
                                        cancel_refund_policy=payload.cancel_refund_policy,
                                        quality_terms=payload.quality_terms,
                                        price_change_policy=payload.price_change_policy,
                                        shortage_policy=payload.shortage_policy,
                                        benefit_note=payload.benefit_note)
    db.commit()
    return {"id": c.id, "campaign_number": c.campaign_number, "status": c.status}


class QuoteIn(BaseModel):
    supplier_name: str
    item_title: str
    unit_price_rials: int = Field(gt=0)
    valid_days: int = 7
    delivery_days: int | None = None
    return_terms: str | None = None
    tier_prices: dict | None = None
    cert_note: str | None = None


@router.post("/markets/{market_id}/welfare-campaigns/{cid}/quotes")
def add_quote(market_id: int, cid: int, payload: QuoteIn, db: Session = Depends(get_db),
              user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    q = welfare_service.add_quote(db, market_id, user, campaign_id=cid,
                                  supplier_name=payload.supplier_name,
                                  item_title=payload.item_title,
                                  unit_price_rials=payload.unit_price_rials,
                                  valid_days=payload.valid_days,
                                  delivery_days=payload.delivery_days,
                                  return_terms=payload.return_terms,
                                  tier_prices=payload.tier_prices,
                                  cert_note=payload.cert_note)
    db.commit()
    return {"id": q.id, "supplier_name": q.supplier_name,
            "valid_until": q.valid_until.isoformat() if q.valid_until else None}


class QuoteEvalIn(BaseModel):
    price_score: int = Field(ge=0, le=5)
    quality_score: int = Field(ge=0, le=5)
    note: str
    gift_declared: bool = False


@router.post("/markets/{market_id}/welfare-campaigns/{cid}/quotes/{qid}/evaluate")
def evaluate_quote(market_id: int, cid: int, qid: int, payload: QuoteEvalIn,
                   db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    q = welfare_service.evaluate_quote(db, market_id, user, qid, price_score=payload.price_score,
                                       quality_score=payload.quality_score, note=payload.note,
                                       gift_declared=payload.gift_declared)
    db.commit()
    return {"id": q.id, "eval_price_score": q.eval_price_score,
            "eval_quality_score": q.eval_quality_score}


class ApproveIn(BaseModel):
    selected_quote_id: int
    selection_reason: str
    conflict_disclosure: str


@router.post("/markets/{market_id}/welfare-campaigns/{cid}/approve")
def approve_campaign(market_id: int, cid: int, payload: ApproveIn,
                     db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    feature_service.assert_op_allowed(
        db, market_id, "groupbuy.publish_campaign",
        role=feature_service.user_market_role(db, market_id, user))
    c = welfare_service.approve_campaign(db, market_id, user, cid,
                                         selected_quote_id=payload.selected_quote_id,
                                         selection_reason=payload.selection_reason,
                                         conflict_disclosure=payload.conflict_disclosure)
    db.commit()
    return {"id": c.id, "status": c.status, "supplier_name": c.supplier_name}


class CommitIn(BaseModel):
    qty: int = Field(gt=0)


@router.post("/markets/{market_id}/welfare-campaigns/{cid}/commit")
def commit_campaign(market_id: int, cid: int, payload: CommitIn,
                    db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    feature_service.assert_op_allowed(db, market_id, "groupbuy.accept_commitment", role="buyer")
    cm = welfare_service.commit(db, cid, user, qty=payload.qty)
    db.commit()
    return {"qty": cm.qty, "unit_price_rials": cm.unit_price_rials, "paid": cm.paid}


@router.post("/markets/{market_id}/welfare-campaigns/{cid}/pay")
def pay_campaign(market_id: int, cid: int, db: Session = Depends(get_db),
                 user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    cm = welfare_service.pay_commitment(db, cid, user)
    db.commit()
    return {"qty": cm.qty, "paid": cm.paid, "refunded": cm.refunded}


class GoodsReceiptIn(BaseModel):
    qty_expected: int = Field(gt=0)
    qty_received: int = Field(ge=0)
    batch_ref: str | None = None
    shortage_note: str | None = None
    quality_note: str | None = None


@router.post("/markets/{market_id}/welfare-campaigns/{cid}/goods-receipt")
def goods_receipt(market_id: int, cid: int, payload: GoodsReceiptIn,
                  db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    gr = welfare_service.goods_receipt(db, cid, user, qty_expected=payload.qty_expected,
                                       qty_received=payload.qty_received,
                                       batch_ref=payload.batch_ref,
                                       shortage_note=payload.shortage_note,
                                       quality_note=payload.quality_note)
    db.commit()
    return {"id": gr.id, "qty_received": gr.qty_received}


class AllocateIn(BaseModel):
    user_id: int
    batch_ref: str | None = None


@router.post("/markets/{market_id}/welfare-campaigns/{cid}/allocate")
def allocate(market_id: int, cid: int, payload: AllocateIn, db: Session = Depends(get_db),
             user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    cm = welfare_service.allocate(db, cid, payload.user_id, payload.batch_ref)
    db.commit()
    return {"user_id": cm.user_id, "allocated_batch_ref": cm.allocated_batch_ref}


@router.post("/markets/{market_id}/welfare-campaigns/{cid}/cancel-unmet")
def cancel_unmet(market_id: int, cid: int, db: Session = Depends(get_db),
                 user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    c = welfare_service.cancel_unmet(db, cid, user)
    db.commit()
    return {"id": c.id, "status": c.status, "quota_progress": c.quota_progress}
