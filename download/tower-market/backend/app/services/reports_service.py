"""گزارش‌های مدیر برج — فقط برای همان بازار."""
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (ApprovalRequest, ApprovalStatus, Delivery, Dispute,
                        DisputeStatus, IntegrationEvent, IntegrationEventStatus, Membership,
                        MembershipStatus, Offer, OfferStatus, Order, OrderStatus, Payment,
                        PaymentStatus, SellerOrder, SellerOrderStatus, SellerProfile,
                        SellerProfileStatus, Settlement, SettlementStatus)


def admin_dashboard(db: Session, market_id: int) -> dict:
    def count(q) -> int:
        return q.count()

    def scalar(q) -> int:
        return q.scalar() or 0

    return {
        "memberships": {
            "pending": count(db.query(Membership).filter(Membership.market_id == market_id,
                                                         Membership.status == MembershipStatus.pending)),
            "active": count(db.query(Membership).filter(Membership.market_id == market_id,
                                                        Membership.status == MembershipStatus.active)),
        },
        "sellers": {
            "pending_applications": count(db.query(SellerProfile).filter(
                SellerProfile.market_id == market_id,
                SellerProfile.status == SellerProfileStatus.pending)),
            "approved": count(db.query(SellerProfile).filter(
                SellerProfile.market_id == market_id,
                SellerProfile.status == SellerProfileStatus.approved)),
        },
        "approvals_pending": count(db.query(ApprovalRequest).filter(
            ApprovalRequest.market_id == market_id,
            ApprovalRequest.status == ApprovalStatus.pending)),
        "offers": {
            "active": count(db.query(Offer).filter(Offer.market_id == market_id,
                                                   Offer.status == OfferStatus.active)),
        },
        "orders": {
            row[0]: row[1]
            for row in db.query(Order.status, func.count(Order.id))
            .filter(Order.market_id == market_id).group_by(Order.status)
        },
        "revenue": {
            "paid_rials": scalar(db.query(func.sum(Payment.amount_rials)).join(
                Order, Order.id == Payment.order_id).filter(
                    Order.market_id == market_id,
                    Payment.status.in_([PaymentStatus.success, PaymentStatus.partially_refunded,
                                        PaymentStatus.refunded]))),
        },
        "settlements": {
            "pending_count": count(db.query(Settlement).filter(Settlement.market_id == market_id,
                                                               Settlement.status == SettlementStatus.pending)),
        },
        "disputes_open": count(db.query(Dispute).filter(Dispute.market_id == market_id,
                                                        Dispute.status == DisputeStatus.open)),
        "integration_events_dead": count(db.query(IntegrationEvent).filter(
            IntegrationEvent.status == IntegrationEventStatus.dead)),
    }


def admin_sales_report(db: Session, market_id: int, *, days: int = 30) -> list[dict]:
    """گزارش فروش روزانه (بر پایهٔ سفارش‌های پرداخت‌شده) برای نمودار مدیریت."""
    from datetime import timedelta

    from app.core.security import now_utc
    start = now_utc() - timedelta(days=days)
    rows = (
        db.query(func.date(Order.paid_at), func.count(Order.id), func.sum(Order.total_rials))
        .filter(Order.market_id == market_id,
                Order.paid_at >= start,
                Order.status.in_([OrderStatus.paid, OrderStatus.processing,
                                  OrderStatus.completed]))
        .group_by(func.date(Order.paid_at))
        .order_by(func.date(Order.paid_at))
        .all()
    )
    return [{"date": str(r[0]), "orders": r[1], "total_rials": r[2] or 0} for r in rows]


def admin_delivery_stats(db: Session, market_id: int) -> dict:
    rows = (db.query(Delivery.method, func.count(Delivery.id))
            .filter(Delivery.market_id == market_id)
            .group_by(Delivery.method).all())
    return {str(method): cnt for method, cnt in rows}
