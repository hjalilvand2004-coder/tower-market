"""داشبورد خوش‌آمد نقش‌محور — آمار واقعی سامانه متناسب با نقش و کاربر برای صفحهٔ اول پس از لاگین (v1.14).

هر بخش فقط داده‌هایی را برمی‌گرداند که کاربر طبق نقش فعال خود مجاز به دیدن آن است:
- خریدار/ساکن: سفارش‌های من، کیف پول، شارژ من، نظرسنجی و کمپین‌های فعال برج، پرونده‌های باز من
- فروشنده: عرضه‌های من، سفارش‌های دریافتی، تسویه‌های در انتظار
- اپراتور گره: صف‌های گرهٔ خودش (در انتظار/آماده‌سازی/آماده تحویل/تحویل‌شده/در مسیر/مغایرت)
- مدیر برج: آمار بازار (عضویت‌ها، تأییدها، سفارش‌ها، درآمد، اختلاف‌ها) از reports_service
- حسابدار: وضعیت شارژ ماهانهٔ برج
"""
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import now_utc
from app.models import (Membership, MembershipStatus, MarketRole, Notification,
                        RoleAssignment)
from app.models.charges import ChargeAssessment
from app.models.catalog import Offer
from app.models.enums import (CaseStatus, GroupStatus, MovementStatus, OfferStatus,
                              OrderStatus, SellerOrderStatus, SellerProfileStatus,
                              SurveyStatus, WelfareCampaignStatus)
from app.models.fulfillment import (CustodyEvent, FulfillmentGroup, FulfillmentNode,
                                    NodeOperator, StockMovement)
from app.models.governance import DisputeCase, WelfareCampaign
from app.models.market import Market
from app.models.order import Order, OrderItem, SellerOrder
from app.models.payment import Payment, PaymentStatus
from app.models.seller import SellerProfile
from app.models.survey import Survey, SurveyEligibleVoter, SurveyParticipation
from app.models.user import User
from app.models.wallet import WalletAccount
from app.services import reports_service

# نام پیش‌فرض برج وقتی هیچ برجی ثبت/انتخاب نشده باشد (درخواست کاربر)
FALLBACK_TOWER = "برج ارکیده"

BUYER_OPEN_STATUSES = {OrderStatus.pending_payment, OrderStatus.paid, OrderStatus.processing}
SELLER_OPEN_STATUSES = {SellerOrderStatus.pending_accept, SellerOrderStatus.accepted,
                        SellerOrderStatus.preparing, SellerOrderStatus.ready}
CAMPAIGN_ACTIVE_STATUSES = {WelfareCampaignStatus.collecting, WelfareCampaignStatus.evaluating,
                            WelfareCampaignStatus.approved, WelfareCampaignStatus.ordering}
CASE_NOT_CLOSED = {CaseStatus.submitted, CaseStatus.triaged, CaseStatus.assigned,
                   CaseStatus.awaiting_response, CaseStatus.settlement_proposed,
                   CaseStatus.decided, CaseStatus.appealed, CaseStatus.second_review}
NODE_QUEUES = [GroupStatus.pending, GroupStatus.preparing, GroupStatus.ready, GroupStatus.delivered]
OPERATOR_NODE_STATUSES = {GroupStatus.pending, GroupStatus.preparing, GroupStatus.ready}
ORDER_STATUS_LIST = [OrderStatus.pending_payment, OrderStatus.paid, OrderStatus.processing,
                     OrderStatus.completed, OrderStatus.cancelled]
SELLER_ORDER_STATUS_LIST = [SellerOrderStatus.pending_accept, SellerOrderStatus.accepted,
                            SellerOrderStatus.preparing, SellerOrderStatus.ready,
                            SellerOrderStatus.delivered, SellerOrderStatus.rejected,
                            SellerOrderStatus.cancelled]


def _counts(db: Session, model, filters: dict, key_col) -> dict:
    q = db.query(key_col, func.count(model.id))
    for col, val in filters.items():
        q = q.filter(col.in_(val)) if isinstance(val, (list, set, tuple)) else q.filter(col == val)
    return {row[0]: row[1] for row in q.group_by(key_col).all()}


def _order_rows(db: Session, orders: list[Order]) -> list[dict]:
    """خلاصهٔ سفارش‌ها با نام نخستین قلم و فروشگاه فروشنده — برای ویجت «آخرین سفارش‌ها»."""
    out = []
    for o in orders:
        first_item = (db.query(OrderItem).filter(OrderItem.order_id == o.id)
                      .order_by(OrderItem.id).first())
        seller_row = (db.query(SellerProfile).join(SellerOrder, SellerOrder.seller_profile_id == SellerProfile.id)
                      .filter(SellerOrder.order_id == o.id).first())
        out.append({
            "id": o.id,
            "order_number": o.order_number,
            "status": o.status,
            "total_rials": o.total_rials,
            "created_at": o.created_at.isoformat() if o.created_at else None,
            "first_item_title": first_item.title if first_item else None,
            "first_item_image": first_item.image_url if first_item else None,
            "seller_name": seller_row.display_name if seller_row else None,
        })
    return out


def _seller_order_rows(db: Session, rows: list[SellerOrder]) -> list[dict]:
    out = []
    for so in rows:
        profile = db.get(SellerProfile, so.seller_profile_id)
        first_item = (db.query(OrderItem).filter(OrderItem.seller_order_id == so.id)
                      .order_by(OrderItem.id).first())
        out.append({
            "id": so.id,
            "sub_number": so.sub_number,
            "status": so.status,
            "total_rials": so.total_rials,
            "created_at": so.created_at.isoformat() if so.created_at else None,
            "seller_name": profile.display_name if profile else None,
            "first_item_title": first_item.title if first_item else None,
        })
    return out


def build_dashboard(db: Session, user: User, market_id: int | None = None) -> dict:
    ms_all = db.query(Membership).filter(Membership.user_id == user.id).all()
    active_ms = [m for m in ms_all if m.status == MembershipStatus.active]

    membership = None
    market = None
    if market_id:
        membership = next((m for m in active_ms if m.market_id == market_id), None)
        if membership is None:
            market = db.get(Market, market_id)  # مثلاً ابرمدیر بدون عضویت فعال
    if membership is None and not market_id:
        membership = active_ms[0] if active_ms else None
    if membership is None and market is None and not market_id:
        # مدیر/حسابدار/اپراتور ممکن است نقش فعال داشته باشد ولی عضویت فعال ثبت نشده باشد
        ra = (db.query(RoleAssignment)
              .filter(RoleAssignment.user_id == user.id,
                      RoleAssignment.is_active == True,  # noqa: E712
                      RoleAssignment.market_id.isnot(None))
              .order_by(RoleAssignment.id).first())
        if ra:
            market = db.get(Market, ra.market_id)
    if market is None and membership is not None:
        market = db.get(Market, membership.market_id)

    mkt_id = membership.market_id if membership else (market.id if market else market_id)

    roles = {ra.role for ra in db.query(RoleAssignment).filter(
        RoleAssignment.user_id == user.id,
        RoleAssignment.is_active == True,  # noqa: E712
        RoleAssignment.market_id == mkt_id,
    ).all()} if mkt_id else set()
    if membership:
        roles.add(MarketRole.buyer)
    if user.is_super_admin and mkt_id:
        roles.add(MarketRole.market_admin)

    display_name = (user.full_name or (membership.alias if membership else None)
                    or user.phone or FALLBACK_TOWER)
    words = [w for w in (display_name or "").split() if w]
    unit_number = membership.unit.unit_number if membership and membership.unit else None

    # اعلان‌های موکول‌شده به پایان ساعات سکوت هنوز «نرسیده» محسوب می‌شوند (v1.15)
    from app.core.security import now_utc as _now
    _n = _now()
    notif_q = (db.query(Notification)
               .filter(Notification.user_id == user.id,
                       Notification.read_at.is_(None),
                       (Notification.deliver_after.is_(None)) |
                       (Notification.deliver_after <= _n)))
    data: dict = {
        "version": "1.15.0",
        "tower": {
            "name": (market.name if market else None) or FALLBACK_TOWER,
            "address": (market.address if market else None),
        },
        "user": {
            "full_name": user.full_name,
            "display_name": display_name,
            "first_name": words[0] if words else display_name,
            "initials": "".join(w[0] for w in words[:2]) or "؟",
            "unit": unit_number,
            "is_super_admin": user.is_super_admin,
            "roles": sorted(str(r) for r in roles),
        },
        "market_id": mkt_id,
        "notifications_unread": notif_q.count(),
    }

    # ── کیف پول و اعتبار (همهٔ اعضا) ──
    wallet = None
    if mkt_id:
        wa = db.query(WalletAccount).filter(WalletAccount.market_id == mkt_id,
                                            WalletAccount.user_id == user.id).first()
        if wa:
            wallet = {"balance_rials": wa.balance_rials, "credit_limit_rials": wa.credit_limit_rials,
                      "credit_used_rials": wa.credit_used_rials}
    data["wallet"] = wallet

    # ── خریدار/ساکن ──
    buyer = None
    if membership:
        oq = db.query(Order).filter(Order.market_id == mkt_id, Order.buyer_id == user.id)
        status_counts = _counts(db, Order, {Order.market_id: mkt_id, Order.buyer_id: user.id}, Order.status)
        orders_total = sum(status_counts.values())
        recent_orders = oq.order_by(Order.id.desc()).limit(3).all()
        tracking_row = (oq.filter(~Order.status.in_([OrderStatus.cancelled, OrderStatus.expired]))
                        .order_by(Order.id.desc()).first())
        pickup_ready = (db.query(func.count(FulfillmentGroup.id))
                        .join(SellerOrder, FulfillmentGroup.seller_order_id == SellerOrder.id)
                        .join(Order, SellerOrder.order_id == Order.id)
                        .filter(Order.buyer_id == user.id, Order.market_id == mkt_id,
                                FulfillmentGroup.status == GroupStatus.ready).scalar() or 0)
        buyer = {
            "orders_total": orders_total,
            "orders_open": sum(n for s, n in status_counts.items() if s in BUYER_OPEN_STATUSES),
            "status_counts": {str(k): v for k, v in status_counts.items()},
            "pickup_ready_count": pickup_ready,
            "recent": _order_rows(db, recent_orders),
            "tracking": ({"id": tracking_row.id, "order_number": tracking_row.order_number,
                          "status": tracking_row.status,
                          "total_rials": tracking_row.total_rials,
                          "created_at": (tracking_row.created_at.isoformat()
                                         if tracking_row.created_at else None)}
                         if tracking_row else None),
        }
        # شارژ ماهانهٔ من — قبض‌های واحد عضویت
        if membership.unit_id:
            aq = db.query(ChargeAssessment).filter(
                ChargeAssessment.market_id == mkt_id,
                ChargeAssessment.unit_id == membership.unit_id,
                ChargeAssessment.voided_at.is_(None))
            unpaid = aq.filter(ChargeAssessment.status.in_(["unpaid", "partial"])).all()
            data["my_charges"] = {
                "unpaid_count": len(unpaid),
                "remaining_rials": sum(max(a.amount_rials - a.paid_rials, 0) for a in unpaid),
            }
        data["my_cases_open"] = db.query(DisputeCase).filter(
            DisputeCase.market_id == mkt_id, DisputeCase.raised_by_id == user.id,
            DisputeCase.status.in_(CASE_NOT_CLOSED)).count() if mkt_id else 0
    data["buyer"] = buyer

    # ── فروشنده ──
    seller = None
    if mkt_id and MarketRole.seller in roles:
        profiles = db.query(SellerProfile).filter(
            SellerProfile.market_id == mkt_id, SellerProfile.user_id == user.id).all()
        profile_ids = [p.id for p in profiles]
        if profile_ids:
            so_counts = _counts(db, SellerOrder, {SellerOrder.market_id: mkt_id,
                                                  SellerOrder.seller_profile_id: profile_ids},
                                SellerOrder.status)
            open_count = sum(n for s, n in so_counts.items() if s in SELLER_OPEN_STATUSES)
            delivered = sum(n for s, n in so_counts.items() if s == SellerOrderStatus.delivered)
            finished = delivered + so_counts.get(SellerOrderStatus.rejected, 0) \
                + so_counts.get(SellerOrderStatus.cancelled, 0)
            recent = (db.query(SellerOrder)
                      .filter(SellerOrder.market_id == mkt_id,
                              SellerOrder.seller_profile_id.in_(profile_ids))
                      .order_by(SellerOrder.id.desc()).limit(3).all())
            offers_q = db.query(Offer).filter(Offer.seller_profile_id.in_(profile_ids))
            offer_counts = _counts(db, Offer, {Offer.seller_profile_id: profile_ids}, Offer.status)
            seller = {
                "shop_name": profiles[0].display_name,
                "offers_active": offer_counts.get(OfferStatus.active, 0),
                "offers_pending_review": offer_counts.get(OfferStatus.pending_review, 0),
                "orders_open": open_count,
                "orders_total": sum(so_counts.values()),
                "completion_rate": (round(delivered * 100 / finished) if finished else None),
                "settlements_pending": so_counts.get(SellerOrderStatus.delivered, 0),
                "status_counts": {str(k): v for k, v in so_counts.items()},
                "recent": _seller_order_rows(db, recent),
            }
    data["seller"] = seller

    # ── اپراتور گره (فروشگاه برج) ──
    operator = None
    if mkt_id:
        ops = (db.query(NodeOperator, FulfillmentNode)
               .join(FulfillmentNode, FulfillmentNode.id == NodeOperator.node_id)
               .filter(NodeOperator.user_id == user.id, NodeOperator.is_active == True,  # noqa: E712
                       FulfillmentNode.market_id == mkt_id).all())
        if ops:
            node_ids = [n.id for _, n in ops]
            g_counts = _counts(db, FulfillmentGroup, {FulfillmentGroup.market_id: mkt_id,
                                                      FulfillmentGroup.node_id: node_ids},
                               FulfillmentGroup.status)
            open_groups = sum(g_counts.get(s, 0) for s in OPERATOR_NODE_STATUSES)
            in_transit = (db.query(StockMovement).filter(
                StockMovement.node_id.in_(node_ids),
                StockMovement.status == MovementStatus.in_transit).count())
            discrepancies = (db.query(CustodyEvent).filter(
                CustodyEvent.node_id.in_(node_ids),
                CustodyEvent.event_type.in_(["shortage", "count"])).count())
            operator = {
                "nodes": [{"id": n.id, "name": n.name, "location_text": n.location_text}
                          for _, n in ops],
                "queues": {str(s): g_counts.get(s, 0) for s in NODE_QUEUES},
                "open_groups": open_groups,
                "in_transit_count": in_transit,
                "discrepancy_count": discrepancies,
            }
    data["operator"] = operator

    # ── مدیر برج ──
    admin = None
    if mkt_id and MarketRole.market_admin in roles:
        base = reports_service.admin_dashboard(db, mkt_id)
        recent_orders = (db.query(Order).filter(Order.market_id == mkt_id)
                         .order_by(Order.id.desc()).limit(5).all())
        admin = {
            "memberships": base.get("memberships"),
            "sellers": base.get("sellers"),
            "approvals_pending": base.get("approvals_pending"),
            "offers_active": (base.get("offers") or {}).get("active", 0),
            "orders": base.get("orders"),
            "revenue": base.get("revenue"),
            "settlements": base.get("settlements"),
            "disputes_open": base.get("disputes_open"),
            "recent": _order_rows(db, recent_orders),
        }
    data["admin"] = admin

    # ── حسابدار برج ──
    finance = None
    if mkt_id and (MarketRole.market_admin in roles
                   or any(ra.role == "finance_officer" for ra in db.query(RoleAssignment).filter(
                       RoleAssignment.user_id == user.id, RoleAssignment.is_active == True,  # noqa: E712
                       RoleAssignment.market_id == mkt_id).all())):
        aq = db.query(ChargeAssessment).filter(
            ChargeAssessment.market_id == mkt_id, ChargeAssessment.voided_at.is_(None))
        unpaid = aq.filter(ChargeAssessment.status.in_(["unpaid", "partial"])).all()
        finance = {
            "unpaid_count": len(unpaid),
            "unpaid_remaining_rials": sum(max(a.amount_rials - a.paid_rials, 0) for a in unpaid),
            "paid_count": aq.filter(ChargeAssessment.status == "paid").count(),
            "assessments_total": aq.count(),
        }
    data["finance"] = finance

    # ── زندگی برج: نظرسنجی و خرید تجمیعی ──
    if mkt_id:
        data["open_surveys"] = db.query(Survey).filter(
            Survey.market_id == mkt_id,
            Survey.status.in_([SurveyStatus.open, SurveyStatus.published])).count()
        camp_q = db.query(WelfareCampaign).filter(
            WelfareCampaign.market_id == mkt_id,
            WelfareCampaign.status.in_(CAMPAIGN_ACTIVE_STATUSES)).order_by(WelfareCampaign.id.desc())
        data["active_campaigns"] = camp_q.count()
        latest_camp = camp_q.first()
        data["latest_campaign"] = ({"title": latest_camp.title, "status": latest_camp.status,
                                    "min_quota": latest_camp.min_quota,
                                    "unit_price_rials": latest_camp.unit_price_rials}
                                   if latest_camp else None)

    # ── دونات نقش‌محور ──
    if admin is not None:
        donut_key, donut_counts, donut_label = "orders", data["admin"]["orders"] or {}, "سفارش بازار"
        donut_list = ORDER_STATUS_LIST
    elif seller is not None:
        donut_key, donut_counts, donut_label = "seller_orders", seller["status_counts"], "سفارش دریافتی"
        donut_list = SELLER_ORDER_STATUS_LIST
    elif operator is not None:
        donut_key, donut_counts, donut_label = "node_queues", operator["queues"], "صف گره"
        donut_list = NODE_QUEUES
    elif buyer is not None:
        donut_key, donut_counts, donut_label = "orders", buyer["status_counts"], "سفارش من"
        donut_list = ORDER_STATUS_LIST
    else:
        donut_key, donut_counts, donut_label, donut_list = None, {}, "", []
    data["donut"] = {
        "kind": donut_key,
        "label": donut_label,
        "total": sum(donut_counts.values()),
        "segments": [{"key": str(s), "count": donut_counts.get(str(s), 0)} for s in donut_list],
    }

    # «امروز در برج» — کارت‌های اقدام واقعی بالای داشبورد (v1.15)
    data["today"] = build_today(db, user, market_id=mkt_id)
    return data


# ────────────────────────────────────────────── «امروز در برج» (v1.15)
def build_today(db: Session, user: User, market_id: int | None = None) -> dict:
    """کارت‌های اقدام واقعی به‌جای کارت‌های تزئینی — ساکن در چند ثانیه بفهمد
    امروز چه کاری دارد: چه چیزی آمادهٔ دریافت است، کجا باید تصمیم بگیرد و
    کدام فرصت یا نظرسنجی تا فردا باز است. هر کارت: برچسب متنی + آیکون + مسیر."""
    now = now_utc()

    # حل عضویت/نقش — همان قواعد build_dashboard
    ms_all = db.query(Membership).filter(Membership.user_id == user.id).all()
    active_ms = [m for m in ms_all if m.status == MembershipStatus.active]
    membership = next((m for m in active_ms if m.market_id == market_id), None) \
        if market_id else (active_ms[0] if active_ms else None)
    if membership is None and market_id:
        market = db.get(Market, market_id)
        mkt_id = market.id if market else market_id
    else:
        mkt_id = membership.market_id if membership else market_id
    roles = {ra.role for ra in db.query(RoleAssignment).filter(
        RoleAssignment.user_id == user.id, RoleAssignment.is_active == True,  # noqa: E712
        RoleAssignment.market_id == mkt_id).all()} if mkt_id else set()
    if membership:
        roles.add(MarketRole.buyer)
    if user.is_super_admin and mkt_id:
        roles.add(MarketRole.market_admin)

    actions: list[dict] = []

    def add(kind: str, icon: str, title: str, message: str, route: str, *,
            urgency: str = "info", deadline_at=None, count: int | None = None) -> None:
        actions.append({
            "kind": kind, "icon": icon, "title": title, "message": message,
            "route": route, "urgency": urgency, "deadline_at": deadline_at, "count": count,
        })

    def iso(dt) -> str | None:
        return dt.isoformat() if dt else None

    # ── خریدار / ساکن
    if membership:
        ready_groups = (db.query(FulfillmentGroup, SellerOrder, Order)
                        .join(SellerOrder, FulfillmentGroup.seller_order_id == SellerOrder.id)
                        .join(Order, SellerOrder.order_id == Order.id)
                        .filter(Order.buyer_id == user.id, Order.market_id == mkt_id,
                                FulfillmentGroup.status == GroupStatus.ready)
                        .order_by(FulfillmentGroup.due_at).limit(3).all())
        for g, sub, order in ready_groups:
            overdue = g.due_at is not None and g.due_at < now
            add("pickup_ready", "inventory_2",
                "آمادهٔ دریافت",
                f"بخشی از سفارش {order.order_number} در فروشگاه برج آماده است"
                + ("؛ موعد دریافت گذشته است" if overdue else "؛ با کد دریافت در صفحهٔ سفارش"),
                route=f"/orders/{order.id}",
                urgency="urgent" if overdue else "action", deadline_at=iso(g.due_at))

        # نیازمند تصمیم: گروه شکست‌خوردهٔ سفارش پرداخت‌شده، یا گروه در جریان روی گره‌ای
        # که دیگر فعال نیست — خریدار باید مسیر را انتخاب کند، نه انتقال بی‌صدا (v1.15)
        decision_groups = (db.query(FulfillmentGroup, SellerOrder, Order)
                           .join(SellerOrder, FulfillmentGroup.seller_order_id == SellerOrder.id)
                           .join(Order, SellerOrder.order_id == Order.id)
                           .join(Payment, Payment.order_id == Order.id)
                           .outerjoin(FulfillmentNode,
                                      FulfillmentNode.id == FulfillmentGroup.node_id)
                           .filter(Order.buyer_id == user.id, Order.market_id == mkt_id,
                                   Payment.status.in_([PaymentStatus.success,
                                                       PaymentStatus.partially_refunded]),
                                   ((FulfillmentGroup.status == GroupStatus.failed) |
                                    ((FulfillmentGroup.status.in_(
                                        [GroupStatus.pending, GroupStatus.preparing,
                                         GroupStatus.ready])) &
                                     (FulfillmentNode.is_active == False))))  # noqa: E712
                           .order_by(FulfillmentGroup.id.desc()).limit(2).all())
        for g, sub, order in decision_groups:
            add("needs_decision", "alt_route",
                "نیازمند تصمیم شما",
                f"اجرا در فروشگاه برج برای بخشی از سفارش {order.order_number} انجام نشد؛ "
                "تحویل مستقیم یا بازپرداخت همین بخش را انتخاب کنید",
                route=f"/orders/{order.id}", urgency="urgent")

        if membership.unit_id:
            unpaid = (db.query(ChargeAssessment)
                      .filter(ChargeAssessment.market_id == mkt_id,
                              ChargeAssessment.unit_id == membership.unit_id,
                              ChargeAssessment.voided_at.is_(None),
                              ChargeAssessment.status.in_(["unpaid", "partial"])).all())
            if unpaid:
                add("charge_due", "receipt_long",
                    "شارژ معوق واحد",
                    f"{len(unpaid)} قبض شارژ پرداخت‌نشده دارید",
                    route="/my-charges", urgency="action", count=len(unpaid))

        near_quota = (db.query(WelfareCampaign)
                      .filter(WelfareCampaign.market_id == mkt_id,
                              WelfareCampaign.status == WelfareCampaignStatus.collecting,
                              WelfareCampaign.min_quota.isnot(None),
                              WelfareCampaign.quota_progress * 100 >=
                              WelfareCampaign.min_quota * 60)
                      .order_by(WelfareCampaign.id.desc()).limit(2).all())
        for c in near_quota:
            add("campaign_quorum", "groups",
                "خرید جمعی نزدیک حد نصاب",
                f"کارزار «{c.title[:40]}» به حد نصاب نزدیک شده است "
                f"({c.quota_progress} از {c.min_quota})؛ شرایط و قیمت نهایی را ببینید",
                route="/welfare", urgency="action")

        # نظرسنجی در حال بستن — که کاربر واجد شرایط است و هنوز شرکت نکرده
        closing = (db.query(Survey).filter(
            Survey.market_id == mkt_id, Survey.status == SurveyStatus.open,
            Survey.ends_at.isnot(None), Survey.ends_at <= now + timedelta(hours=48),
            Survey.ends_at > now).order_by(Survey.ends_at).limit(2).all())
        for s in closing:
            eligible = db.query(SurveyEligibleVoter).filter(
                SurveyEligibleVoter.survey_id == s.id,
                SurveyEligibleVoter.user_id == user.id).first()
            participated = db.query(SurveyParticipation).filter(
                SurveyParticipation.survey_id == s.id,
                SurveyParticipation.user_id == user.id).first() is not None
            if eligible is not None and not participated:
                add("survey_closing", "how_to_vote",
                    "صدای ساکنان",
                    f"نظرخواهی «{s.title[:40]}» تا فردا باز است؛ نظر شما در تصمیم برج اثر دارد",
                    route="/surveys", urgency="action", deadline_at=iso(s.ends_at))

    # ── فروشنده
    if mkt_id and MarketRole.seller in roles:
        profile_ids = [p.id for p in db.query(SellerProfile).filter(
            SellerProfile.market_id == mkt_id, SellerProfile.user_id == user.id).all()]
        if profile_ids:
            pending_orders = db.query(SellerOrder).filter(
                SellerOrder.market_id == mkt_id,
                SellerOrder.seller_profile_id.in_(profile_ids),
                SellerOrder.status == SellerOrderStatus.pending_accept).count()
            if pending_orders:
                add("seller_orders", "pending_actions",
                    "سفارش در انتظار پذیرش",
                    f"{pending_orders} سفارش منتظر پاسخ شماست؛ پذیرش/رد را ثبت کنید",
                    route="/seller-orders", urgency="urgent", count=pending_orders)
            pending_offers = db.query(Offer).filter(
                Offer.seller_profile_id.in_(profile_ids),
                Offer.status == OfferStatus.pending_review).count()
            if pending_offers:
                add("seller_offers", "storefront",
                    "عرضه در انتظار تأیید",
                    f"{pending_offers} عرضهٔ شما در بررسی مدیر برج است",
                    route="/seller-offers", urgency="info", count=pending_offers)

    # ── اپراتور گره
    if mkt_id:
        ops = (db.query(FulfillmentNode)
               .join(NodeOperator, NodeOperator.node_id == FulfillmentNode.id)
               .filter(NodeOperator.user_id == user.id, NodeOperator.is_active == True,  # noqa: E712
                       FulfillmentNode.market_id == mkt_id).all())
        node_ids = [n.id for n in ops]
        if node_ids:
            in_transit = db.query(StockMovement).filter(
                StockMovement.node_id.in_(node_ids),
                StockMovement.status == MovementStatus.in_transit).count()
            if in_transit:
                add("node_receive", "local_shipping",
                    "در انتظار دریافت مرسوله",
                    f"{in_transit} مرسوله در راه فروشگاه است؛ دریافت را تأیید کنید",
                    route="/node-ops", urgency="action", count=in_transit)
            ready_n = db.query(FulfillmentGroup).filter(
                FulfillmentGroup.node_id.in_(node_ids),
                FulfillmentGroup.status == GroupStatus.ready).count()
            if ready_n:
                add("node_handover", "handshake",
                    "آمادهٔ تحویل به ساکنان",
                    f"{ready_n} گروه آمادهٔ تحویل با کد دریافت است",
                    route="/node-ops", urgency="action", count=ready_n)
            overdue_n = db.query(FulfillmentGroup).filter(
                FulfillmentGroup.node_id.in_(node_ids),
                FulfillmentGroup.status.in_([GroupStatus.pending, GroupStatus.preparing]),
                FulfillmentGroup.due_at.isnot(None),
                FulfillmentGroup.due_at < now).count()
            if overdue_n:
                add("node_overdue", "schedule",
                    "مانده بیش از مهلت",
                    f"{overdue_n} گروه از موعد تعیین‌شده گذشته است",
                    route="/node-ops", urgency="urgent", count=overdue_n)
            disc_n = db.query(CustodyEvent).filter(
                CustodyEvent.node_id.in_(node_ids),
                CustodyEvent.event_type.in_(["shortage", "count"])).count()
            if disc_n:
                add("node_discrepancy", "report_problem",
                    "مغایرت برای بررسی",
                    f"{disc_n} رخداد کسری/شمارش ثبت شده است؛ بررسی انسانی لازم است",
                    route="/node-ops", urgency="urgent", count=disc_n)

    # ── مدیر برج
    if mkt_id and MarketRole.market_admin in roles:
        base = reports_service.admin_dashboard(db, mkt_id)
        approvals = base.get("approvals_pending") or 0
        if isinstance(approvals, dict):
            total_approvals = sum(int(v) for v in approvals.values())
        else:
            total_approvals = int(approvals)
        if total_approvals:
            add("admin_approvals", "approval",
                "تأییدهای در انتظار",
                f"{total_approvals} درخواست (عضویت/فروشنده/عرضه) منتظر بررسی شماست",
                route="/admin-approvals", urgency="action", count=total_approvals)
        disputes_open = base.get("disputes_open")
        if disputes_open:
            add("admin_disputes", "gavel",
                "پروندهٔ اختلاف باز",
                f"{disputes_open} پرونده در جریان است",
                route="/admin-disputes", urgency="info", count=disputes_open)

    # ترتیب: فوری → اقدام → اطلاع؛ حداکثر ۵ کارت برای تمرکز
    order_rank = {"urgent": 0, "action": 1, "info": 2}
    actions.sort(key=lambda a: order_rank.get(a["urgency"], 3))
    return {"date": now.date().isoformat(), "actions": actions[:5]}
