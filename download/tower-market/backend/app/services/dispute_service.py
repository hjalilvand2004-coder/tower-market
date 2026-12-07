"""شکایات و اختلافات — رسیدگی در محدودهٔ اختیارات مدیر برج."""
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import Dispute, DisputeStatus, Order, SellerOrder, SellerProfile, User
from app.services import audit_service, notification_service


def create(db: Session, order: Order, user: User, *, title: str, description: str | None = None,
           seller_order_id: int | None = None) -> Dispute:
    if order.buyer_id != user.id:
        raise PermissionDenied("این سفارش متعلق به شما نیست")
    if not title or len(title.strip()) < 3:
        raise ValidationError("عنوان شکایت را وارد کنید")
    against_id = None
    if seller_order_id:
        sub = db.get(SellerOrder, seller_order_id)
        if sub is None or sub.order_id != order.id:
            raise NotFound("زیرسفارش یافت نشد")
        against_id = sub.seller_profile_id
    dispute = Dispute(
        market_id=order.market_id, order_id=order.id, seller_order_id=seller_order_id,
        raised_by_id=user.id, against_seller_profile_id=against_id,
        title=title.strip(), description=description,
    )
    db.add(dispute)
    db.flush()
    audit_service.log_action(db, action="dispute.create", market_id=order.market_id, actor=user,
                             entity_type="dispute", entity_id=dispute.id)
    return dispute


def resolve(db: Session, dispute: Dispute, admin: User, *, resolution: str,
            reject: bool = False) -> Dispute:
    if dispute.status != DisputeStatus.open:
        raise Conflict("این شکایت قبلاً بسته شده است")
    dispute.status = DisputeStatus.rejected if reject else DisputeStatus.resolved
    dispute.resolution = resolution
    dispute.resolved_by_id = admin.id
    dispute.resolved_at = now_utc()
    notification_service.notify(
        db, dispute.raised_by_id, type="dispute.closed", title="نتیجهٔ رسیدگی به شکایت",
        body=resolution, market_id=dispute.market_id,
    )
    db.flush()
    audit_service.log_action(db, action=f"dispute.{'reject' if reject else 'resolve'}",
                             market_id=dispute.market_id, actor=admin, actor_role="market_admin",
                             entity_type="dispute", entity_id=dispute.id,
                             after={"status": dispute.status})
    return dispute
