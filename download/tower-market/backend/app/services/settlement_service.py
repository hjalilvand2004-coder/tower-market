"""تسویه با فروشنده — مستقل از وضعیت پرداخت خریدار؛ کارمزد از قوانین بازار."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound
from app.core.security import now_utc
from app.models import MarketRules, Settlement, SettlementStatus, SellerOrder, SellerProfile, User
from app.services import audit_service, notification_service


def seller_user_id(db: Session, seller_profile_id: int) -> int:
    profile = db.get(SellerProfile, seller_profile_id)
    if profile is None:
        raise NotFound("فروشنده یافت نشد")
    return profile.user_id


def create_for_seller_order(db: Session, sub: SellerOrder) -> Settlement | None:
    """در لحظهٔ پذیرش زیرسفارش ساخته می‌شود (وضعیت: در انتظار تسویه)."""
    existing = db.query(Settlement).filter(Settlement.seller_order_id == sub.id).first()
    if existing is not None:
        return existing
    rules = db.get(MarketRules, sub.market_id)
    commission_percent = rules.commission_percent if rules else 5
    gross = sub.total_rials
    commission = round(gross * commission_percent / 100)
    settlement = Settlement(
        seller_order_id=sub.id,
        market_id=sub.market_id,
        seller_profile_id=sub.seller_profile_id,
        gross_rials=gross,
        commission_rials=commission,
        net_rials=gross - commission,
        status=SettlementStatus.pending,
        period_label=now_utc().strftime("%Y-%m"),
    )
    db.add(settlement)
    db.flush()
    return settlement


def settle(db: Session, settlement: Settlement, admin: User) -> Settlement:
    if settlement.status == SettlementStatus.settled:
        raise Conflict("این تسویه قبلاً انجام شده است")

    # دستمزد خدمت گره که فروشنده پرداخت‌کننده است — ردیف مستقل، جدا از کمیسیون برج (v1.13)
    from app.services import fulfillment_service
    node_fees = fulfillment_service.seller_paid_node_fees(db, settlement.seller_order_id)
    if node_fees > 0:
        settlement.net_rials = max(0, settlement.net_rials - node_fees)

    settlement.status = SettlementStatus.settled
    settlement.settled_at = now_utc()
    settlement.settled_by_id = admin.id

    profile = db.get(SellerProfile, settlement.seller_profile_id)
    if profile:
        notification_service.notify(
            db, profile.user_id, type="settlement.done", title="تسویه انجام شد",
            body=f"تسویهٔ مبلغ {settlement.net_rials} ریال به شما انجام شد"
                 + (f" (پس از کسر {node_fees} ریال دستمزد خدمت گره)." if node_fees else "."),
            market_id=settlement.market_id,
        )
    db.flush()
    audit_service.log_action(db, action="settlement.done", market_id=settlement.market_id,
                             actor=admin, actor_role="market_admin",
                             entity_type="settlement", entity_id=settlement.id,
                             after={"net_rials": settlement.net_rials,
                                    "node_fee_rials": node_fees})
    return settlement


def seller_summary(db: Session, profile: SellerProfile) -> dict:
    subs = db.query(SellerOrder).filter(SellerProfile.id == profile.id,
                                        SellerOrder.seller_profile_id == profile.id).all()
    by_status: dict[str, int] = {}
    gross = 0
    for s in subs:
        by_status[s.status] = by_status.get(s.status, 0) + 1
        if s.status == SellerOrderStatus.delivered:
            gross += s.total_rials
    pending_settlement = db.query(Settlement).filter(
        Settlement.seller_profile_id == profile.id,
        Settlement.status == SettlementStatus.pending,
    ).all()
    return {
        "orders_by_status": by_status,
        "delivered_gross_rials": gross,
        "pending_settlement_count": len(pending_settlement),
        "pending_settlement_net_rials": sum(s.net_rials for s in pending_settlement),
    }
