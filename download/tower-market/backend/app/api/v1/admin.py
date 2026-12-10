"""پنل مدیریت برج — همهٔ مسیرها با require_market_admin محافظت می‌شوند."""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import PageParams, get_current_user, require_market_admin
from app.core.errors import Conflict, NotFound, ValidationError
from app.models import (ApprovalRequest, ApprovalStatus, AuditLog, Category, DeliveryMethod,
                        Dispute, DisputeStatus, MarketRules, Membership, MembershipStatus,
                        Order, RoleAssignment, SellerOrder, SellerProfile, Settlement,
                        SettlementStatus, User)
from app.services import (audit_service, catalog_service, dispute_service, membership_service,
                          notification_service, offer_service, order_service, reports_service,
                          seller_service, settlement_service)
from app.api.v1.serializers import (serialize_approval, serialize_category, serialize_dispute,
                                    serialize_order, serialize_rules, serialize_settlement,
                                    serialize_seller_public, serialize_user)

router = APIRouter(prefix="/markets/{market_id}/admin", tags=["admin"])


@router.get("/dashboard")
def dashboard(market_id: int, db: Session = Depends(get_db),
              _ra=Depends(require_market_admin)):
    return reports_service.admin_dashboard(db, market_id)


@router.get("/reports/sales")
def sales_report(market_id: int, db: Session = Depends(get_db),
                 _ra=Depends(require_market_admin), days: int = 30):
    return {"items": reports_service.admin_sales_report(db, market_id, days=min(days, 365))}


# ---------------- عضویت‌ها ----------------
@router.get("/membership-requests")
def membership_requests(market_id: int, db: Session = Depends(get_db),
                        _ra=Depends(require_market_admin), status: str | None = None,
                        page: PageParams = None):
    from app.api.v1.serializers import serialize_membership
    q = db.query(Membership).filter(Membership.market_id == market_id)
    if status:
        q = q.filter(Membership.status == status)
    total = q.count()
    rows = q.order_by(Membership.id.desc()).offset(page.offset).limit(page.page_size).all()
    return {"items": [serialize_membership(db, m) for m in rows],
            "total": total, "page": page.page, "page_size": page.page_size}


class DecideIn(BaseModel):
    note: str | None = None


@router.post("/memberships/{membership_id}/approve")
def approve_membership(market_id: int, membership_id: int, payload: DecideIn,
                       db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                       _ra=Depends(require_market_admin)):
    m = db.get(Membership, membership_id)
    if m is None or m.market_id != market_id:
        raise NotFound("درخواست عضویت یافت نشد")
    membership_service.decide_membership(db, m, admin, approve=True, note=payload.note)
    db.commit()
    return {"ok": True, "status": m.status}


@router.post("/memberships/{membership_id}/reject")
def reject_membership(market_id: int, membership_id: int, payload: DecideIn,
                      db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                      _ra=Depends(require_market_admin)):
    m = db.get(Membership, membership_id)
    if m is None or m.market_id != market_id:
        raise NotFound("درخواست عضویت یافت نشد")
    membership_service.decide_membership(db, m, admin, approve=False, note=payload.note)
    db.commit()
    return {"ok": True, "status": m.status}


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


@router.post("/memberships/{membership_id}/{action}")
def membership_action(market_id: int, membership_id: int, action: str, payload: DecideIn,
                      db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                      _ra=Depends(require_market_admin)):
    m = db.get(Membership, membership_id)
    if m is None or m.market_id != market_id:
        raise NotFound("عضویت یافت نشد")
    mapping = {"suspend": MembershipStatus.suspended, "terminate": MembershipStatus.terminated}
    if action not in mapping:
        raise ValidationError("عملیات نامعتبر")
    membership_service.set_membership_status(db, m, admin, new_status=mapping[action])
    db.commit()
    return {"ok": True, "status": m.status}


# ---------------- تأییدها (فروشنده / عرضه / تغییر عرضه) ----------------
@router.get("/approvals")
def list_approvals(market_id: int, db: Session = Depends(get_db),
                   _ra=Depends(require_market_admin), type: str | None = None,
                   status: str | None = "pending", page: PageParams = None):
    q = db.query(ApprovalRequest).filter(ApprovalRequest.market_id == market_id)
    if type:
        q = q.filter(ApprovalRequest.type == type)
    if status:
        q = q.filter(ApprovalRequest.status == status)
    total = q.count()
    rows = q.order_by(ApprovalRequest.id.desc()).offset(page.offset).limit(page.page_size).all()
    return {"items": [serialize_approval(db, a) for a in rows],
            "total": total, "page": page.page, "page_size": page.page_size}


class ApproveIn(BaseModel):
    note: str | None = None
    approved_categories: list[int] | None = None  # برای seller_application


@router.post("/approvals/{approval_id}/approve")
def approve_approval(market_id: int, approval_id: int, payload: ApproveIn,
                     db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                     _ra=Depends(require_market_admin)):
    approval = db.get(ApprovalRequest, approval_id)
    if approval is None or approval.market_id != market_id:
        raise NotFound("درخواست تأیید یافت نشد")
    if approval.status != ApprovalStatus.pending:
        from app.core.errors import Conflict
        raise Conflict("این درخواست قبلاً تصمیم‌گیری شده است")

    if approval.type == "seller_application":
        cats = payload.approved_categories or []
        seller_service.approve_application(db, approval, admin.id,
                                           approved_categories=cats, note=payload.note)
    elif approval.type in ("offer", "offer_change"):
        offer_service.approve_offer(db, approval, admin.id, note=payload.note)
    else:
        raise ValidationError("نوع درخواست نامشخص")
    db.commit()
    return {"ok": True, "status": approval.status}


@router.post("/approvals/{approval_id}/reject")
def reject_approval(market_id: int, approval_id: int, payload: DecideIn,
                    db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                    _ra=Depends(require_market_admin)):
    approval = db.get(ApprovalRequest, approval_id)
    if approval is None or approval.market_id != market_id:
        raise NotFound("درخواست تأیید یافت نشد")
    if approval.type == "seller_application":
        seller_service.reject_application(db, approval, admin.id, note=payload.note)
    else:
        offer_service.reject_approval(db, approval, admin.id, note=payload.note)
    db.commit()
    return {"ok": True, "status": approval.status}


# ---------------- فروشندگان ----------------
@router.get("/sellers")
def list_sellers(market_id: int, db: Session = Depends(get_db),
                 _ra=Depends(require_market_admin), status: str | None = None):
    q = db.query(SellerProfile).filter(SellerProfile.market_id == market_id)
    if status:
        q = q.filter(SellerProfile.status == status)
    return {"items": [{
        "id": p.id, "display_name": p.display_name, "status": p.status,
        "user": serialize_user(db.get(User, p.user_id)),
        "proposed_categories": p.proposed_categories,
        "description": p.description,
    } for p in q.order_by(SellerProfile.id.desc()).all()]}


class SellerStatusIn(BaseModel):
    status: str  # approved | suspended
    note: str | None = None


@router.post("/sellers/{seller_profile_id}/status")
def seller_status(market_id: int, seller_profile_id: int, payload: SellerStatusIn,
                  db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                  _ra=Depends(require_market_admin)):
    from app.models import SellerProfileStatus
    profile = db.query(SellerProfile).filter(
        SellerProfile.id == seller_profile_id, SellerProfile.market_id == market_id).first()
    if profile is None:
        raise NotFound("فروشنده یافت نشد")
    seller_service.set_seller_status(
        db, profile, admin.id,
        status=SellerProfileStatus(payload.status), note=payload.note)
    db.commit()
    return {"ok": True, "status": profile.status}


# ---------------- قوانین و دسته‌ها ----------------
@router.get("/rules")
def get_rules(market_id: int, db: Session = Depends(get_db), _ra=Depends(require_market_admin)):
    rules = db.get(MarketRules, market_id)
    return serialize_rules(rules) if rules else None


class RulesIn(BaseModel):
    commission_percent: int | None = None
    payment_deadline_minutes: int | None = None
    allow_reviews: bool | None = None
    allow_supply_chain: bool | None = None
    offer_edit_requires_reapproval: bool | None = None
    delivery_methods: list[str] | None = None


@router.put("/rules")
def put_rules(market_id: int, payload: RulesIn, db: Session = Depends(get_db),
              admin: User = Depends(get_current_user), _ra=Depends(require_market_admin)):
    rules = db.get(MarketRules, market_id)
    if rules is None:
        rules = MarketRules(market_id=market_id)
        db.add(rules)
    data = payload.model_dump(exclude_none=True)
    for f in ("delivery_methods",):
        if f in data:
            for m in data[f]:
                if m not in [d.value for d in DeliveryMethod]:
                    raise ValidationError(f"روش تحویل نامعتبر: {m}")
    if "commission_percent" in data and not (0 <= data["commission_percent"] <= 50):
        raise ValidationError("کارمزد باید بین ۰ تا ۵۰ درصد باشد")
    before = serialize_rules(rules)
    for k, v in data.items():
        setattr(rules, k, v)
    rules.updated_by_id = admin.id
    db.commit()
    audit_service.log_action(db, action="rules.update", market_id=market_id, actor=admin,
                             actor_role="market_admin", entity_type="market_rules",
                             entity_id=market_id, before=before, after=data)
    db.commit()
    return serialize_rules(rules)


@router.get("/categories")
def get_categories(market_id: int, db: Session = Depends(get_db),
                   _ra=Depends(require_market_admin)):
    cats = db.query(Category).filter(Category.market_id == market_id).order_by(Category.sort).all()
    return {"items": [serialize_category(c) for c in cats]}


class CategoryIn(BaseModel):
    name: str
    is_allowed: bool = True


@router.post("/categories")
def add_category(market_id: int, payload: CategoryIn, db: Session = Depends(get_db),
                 admin: User = Depends(get_current_user), _ra=Depends(require_market_admin)):
    from app.services import membership_service
    market = membership_service.get_market_or_404(db, market_id)
    cat = catalog_service.create_category(db, market, name=payload.name,
                                          is_allowed=payload.is_allowed)
    db.commit()
    return serialize_category(cat)


@router.patch("/categories/{category_id}")
def patch_category(market_id: int, category_id: int, payload: CategoryIn,
                   db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                   _ra=Depends(require_market_admin)):
    from app.services import membership_service
    market = membership_service.get_market_or_404(db, market_id)
    cat = catalog_service.update_category(db, market, category_id, name=payload.name,
                                          is_allowed=payload.is_allowed)
    db.commit()
    return serialize_category(cat)


# ---------------- سفارش‌ها، تسویه، شکایات، تاریخچه ----------------
@router.get("/orders")
def admin_orders(market_id: int, db: Session = Depends(get_db),
                 _ra=Depends(require_market_admin), page: PageParams = None,
                 status: str | None = None):
    q = db.query(Order).filter(Order.market_id == market_id)
    if status:
        q = q.filter(Order.status == status)
    total = q.count()
    rows = q.order_by(Order.id.desc()).offset(page.offset).limit(page.page_size).all()
    return {"items": [serialize_order(db, o, viewer="admin") for o in rows],
            "total": total, "page": page.page, "page_size": page.page_size}


@router.get("/orders/{order_id}")
def admin_order(market_id: int, order_id: int, db: Session = Depends(get_db),
                _ra=Depends(require_market_admin)):
    order = db.query(Order).filter(Order.id == order_id, Order.market_id == market_id).first()
    if order is None:
        raise NotFound("سفارش یافت نشد")
    return serialize_order(db, order, viewer="admin")


@router.get("/settlements")
def admin_settlements(market_id: int, db: Session = Depends(get_db),
                      _ra=Depends(require_market_admin), status: str | None = "pending"):
    q = db.query(Settlement).filter(Settlement.market_id == market_id)
    if status:
        q = q.filter(Settlement.status == status)
    return {"items": [serialize_settlement(s) for s in
                      q.order_by(Settlement.id.desc()).limit(200).all()]}


@router.post("/settlements/{settlement_id}/settle")
def settle(market_id: int, settlement_id: int, db: Session = Depends(get_db),
           admin: User = Depends(get_current_user), _ra=Depends(require_market_admin)):
    s = db.get(Settlement, settlement_id)
    if s is None or s.market_id != market_id:
        raise NotFound("تسویه یافت نشد")
    settlement_service.settle(db, s, admin)
    db.commit()
    return serialize_settlement(s)


@router.get("/disputes")
def admin_disputes(market_id: int, db: Session = Depends(get_db),
                   _ra=Depends(require_market_admin), status: str | None = "open"):
    q = db.query(Dispute).filter(Dispute.market_id == market_id)
    if status:
        q = q.filter(Dispute.status == status)
    return {"items": [serialize_dispute(db, d) for d in
                      q.order_by(Dispute.id.desc()).limit(200).all()]}


class ResolveIn(BaseModel):
    resolution: str
    reject: bool = False


@router.post("/disputes/{dispute_id}/resolve")
def resolve_dispute(market_id: int, dispute_id: int, payload: ResolveIn,
                    db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                    _ra=Depends(require_market_admin)):
    d = db.get(Dispute, dispute_id)
    if d is None or d.market_id != market_id:
        raise NotFound("شکایت یافت نشد")
    dispute_service.resolve(db, d, admin, resolution=payload.resolution, reject=payload.reject)
    db.commit()
    return serialize_dispute(db, d)


@router.get("/audit")
def admin_audit(market_id: int, db: Session = Depends(get_db),
                _ra=Depends(require_market_admin), page: PageParams = None):
    q = db.query(AuditLog).filter(AuditLog.market_id == market_id)
    total = q.count()
    rows = q.order_by(AuditLog.id.desc()).offset(page.offset).limit(page.page_size).all()
    return {"items": [{
        "id": a.id, "action": a.action, "actor_id": a.actor_id, "actor_role": a.actor_role,
        "entity_type": a.entity_type, "entity_id": a.entity_id,
        "before": a.before, "after": a.after, "created_at": a.created_at.isoformat(),
    } for a in rows], "total": total, "page": page.page, "page_size": page.page_size}




# ---------------- گره انجام سفارش (فروشگاه برج) — v1.13 ----------------
@router.get("/fulfillment-nodes")
def list_nodes(market_id: int, db: Session = Depends(get_db), _ra=Depends(require_market_admin)):
    """گره‌های عملیاتی برج با خدمات، اپراتورها و وضعیت توافق‌ها."""
    from app.models import (NodeCapability, NodeOperator, SellerNodeAgreementVersion,
                            FulfillmentNode, AgreementStatus)
    from app.services import fulfillment_service
    nodes = db.query(FulfillmentNode).filter(
        FulfillmentNode.market_id == market_id).order_by(FulfillmentNode.id).all()
    items = []
    for node in nodes:
        caps = db.query(NodeCapability).filter(NodeCapability.node_id == node.id).all()
        operators = db.query(NodeOperator).join(User, User.id == NodeOperator.user_id).filter(
            NodeOperator.node_id == node.id).all()
        active_agreements = db.query(SellerNodeAgreementVersion).filter(
            SellerNodeAgreementVersion.node_id == node.id,
            SellerNodeAgreementVersion.status == AgreementStatus.active).count()
        items.append({
            "id": node.id, "name": node.name, "location_text": node.location_text,
            "open_hours": node.open_hours, "max_daily_parcels": node.max_daily_parcels,
            "is_active": node.is_active,
            "capabilities": [{
                "id": c.id, "service": c.service, "category_id": c.category_id,
                "allowed": c.allowed, "capacity_limit": c.capacity_limit,
                "fee_payer": c.fee_payer, "fee_mode": c.fee_mode,
                "fee_amount_rials": c.fee_amount_rials, "fee_percent": c.fee_percent,
                "fee_cap_rials": c.fee_cap_rials,
            } for c in caps],
            "operators": [{"id": o.id, "user_id": o.user_id, "is_active": o.is_active,
                           "full_name": u.full_name} for o, u in
                          [(op, db.get(User, op.user_id)) for op in operators]],
            "active_agreements_count": active_agreements,
        })
    return {"items": items}


class NodeIn(BaseModel):
    name: str
    location_text: str | None = None
    open_hours: dict | None = None
    max_daily_parcels: int | None = None


@router.post("/fulfillment-nodes")
def create_node(market_id: int, payload: NodeIn, db: Session = Depends(get_db),
                admin: User = Depends(get_current_user), _ra=Depends(require_market_admin)):
    from app.services import fulfillment_service
    node = fulfillment_service.create_node(
        db, market_id, admin, name=payload.name, location_text=payload.location_text,
        open_hours=payload.open_hours, max_daily_parcels=payload.max_daily_parcels)
    db.commit()
    return {"id": node.id, "name": node.name}


@router.patch("/fulfillment-nodes/{node_id}")
def update_node(market_id: int, node_id: int, payload: dict,
                db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                _ra=Depends(require_market_admin)):
    from app.services import fulfillment_service
    node = fulfillment_service.get_node(db, market_id, node_id)
    fulfillment_service.update_node(db, node, admin, data=payload)
    db.commit()
    return {"id": node.id, "name": node.name, "is_active": node.is_active}


class CapabilityIn(BaseModel):
    service: str
    category_id: int | None = None
    allowed: bool = True
    capacity_limit: int | None = None
    fee_payer: str = "seller"
    fee_mode: str = "fixed"
    fee_amount_rials: int = 0
    fee_percent: int = 0
    fee_cap_rials: int | None = None
    notes: str | None = None


@router.put("/fulfillment-nodes/{node_id}/capabilities")
def upsert_capability(market_id: int, node_id: int, payload: CapabilityIn,
                      db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                      _ra=Depends(require_market_admin)):
    from app.services import fulfillment_service
    node = fulfillment_service.get_node(db, market_id, node_id)
    cap = fulfillment_service.upsert_capability(
        db, node, admin, service=payload.service, category_id=payload.category_id,
        data=payload.model_dump(exclude={"service", "category_id"}))
    db.commit()
    return {"id": cap.id, "service": cap.service, "category_id": cap.category_id}


class OperatorIn(BaseModel):
    user_id: int


@router.post("/fulfillment-nodes/{node_id}/operators")
def add_node_operator(market_id: int, node_id: int, payload: OperatorIn,
                      db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                      _ra=Depends(require_market_admin)):
    """هر اپراتور با حساب شخصی — حساب مشترک برای صندوق/عملیات مجاز نیست."""
    from app.services import fulfillment_service
    node = fulfillment_service.get_node(db, market_id, node_id)
    op = fulfillment_service.add_operator(db, node, admin, user_id=payload.user_id)
    db.commit()
    return {"id": op.id, "user_id": op.user_id}


class AgreementIn(BaseModel):
    seller_profile_id: int
    node_id: int
    terms: dict  # {"services": {"delivery_point": {"fee_mode": "percent", "fee_percent": 3, ...}}}


@router.post("/node-agreements")
def create_agreement(market_id: int, payload: AgreementIn, db: Session = Depends(get_db),
                     admin: User = Depends(get_current_user), _ra=Depends(require_market_admin)):
    """ایجاد نسخهٔ تازهٔ توافق — نسخهٔ قبلی superseded می‌شود و برای سفارش‌های باز معتبر می‌ماند."""
    from app.services import fulfillment_service
    version = fulfillment_service.create_agreement_version(
        db, market_id, admin, seller_profile_id=payload.seller_profile_id,
        node_id=payload.node_id, terms=payload.terms)
    db.commit()
    return {"id": version.id, "version_no": version.version_no, "status": version.status}


@router.get("/node-agreements")
def list_agreements(market_id: int, db: Session = Depends(get_db),
                    _ra=Depends(require_market_admin),
                    node_id: int | None = None, seller_profile_id: int | None = None):
    from app.models import SellerNodeAgreementVersion
    q = db.query(SellerNodeAgreementVersion).filter(SellerNodeAgreementVersion.market_id == market_id)
    if node_id:
        q = q.filter(SellerNodeAgreementVersion.node_id == node_id)
    if seller_profile_id:
        q = q.filter(SellerNodeAgreementVersion.seller_profile_id == seller_profile_id)
    rows = q.order_by(SellerNodeAgreementVersion.id.desc()).limit(100).all()
    return {"items": [{
        "id": v.id, "seller_profile_id": v.seller_profile_id, "node_id": v.node_id,
        "version_no": v.version_no, "status": v.status, "terms": v.terms,
        "accepted_at": v.accepted_at.isoformat() if v.accepted_at else None,
        "terminated_at": v.terminated_at.isoformat() if v.terminated_at else None,
        "terminate_reason": v.terminate_reason,
    } for v in rows]}


class AgreementTerminateIn(BaseModel):
    reason: str


@router.post("/node-agreements/{agreement_id}/terminate")
def terminate_agreement(market_id: int, agreement_id: int, payload: AgreementTerminateIn,
                        db: Session = Depends(get_db), admin: User = Depends(get_current_user),
                        _ra=Depends(require_market_admin)):
    from app.models import SellerNodeAgreementVersion
    from app.services import fulfillment_service
    version = db.get(SellerNodeAgreementVersion, agreement_id)
    if version is None or version.market_id != market_id:
        raise NotFound("توافق یافت نشد")
    fulfillment_service.terminate_agreement(db, version, admin, reason=payload.reason)
    db.commit()
    return {"id": version.id, "status": version.status}
