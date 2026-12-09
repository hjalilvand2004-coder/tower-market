#!/usr/bin/env python3
"""پچ نسخهٔ ۱٫۱۲ بخش ۴ — serializers (مستعار در سفارش/نظر/عضویت) + مهاجرت + logout client."""
BASE = "/home/z/my-project/download/tower-market/backend"

# ───────────────── ۱) serializers — alias در عضویت و سفارش و نظرها ─────────────────
p = f"{BASE}/app/api/v1/serializers.py"
src = open(p).read()

# serialize_membership — alias اضافه شود (خط ۷۴)
src = src.replace('''        "full_name": m.full_name, "requested_at": iso(m.requested_at),''',
'''        "full_name": m.full_name, "alias": m.alias, "requested_at": iso(m.requested_at),''')

# serialize_reviews — خریدار با اسم مستعار نمایش داده شود
src = src.replace('''    """فهرست نظرها با نام نمایشی خریدار."""
    user_ids = {r.buyer_id for r in reviews}
    users = {}
    if user_ids:
        for u in db.query(User).filter(User.id.in_(user_ids)):
            users[u.id] = u.full_name or f"کاربر {u.phone[-4:]}"
    return [
        {
            "id": r.id, "rating": r.rating, "text": r.text,
            "offer_id": r.offer_id, "product_id": r.product_id,
            "buyer_name": users.get(r.buyer_id, "ساکن برج"),
            "created_at": iso(r.created_at),
        }
        for r in reviews
    ]''',
'''    """فهرست نظرها با نام نمایشی خریدار — اولویت با اسم مستعار (v1.12)."""
    from app.services import membership_service
    return [
        {
            "id": r.id, "rating": r.rating, "text": r.text,
            "offer_id": r.offer_id, "product_id": r.product_id,
            "buyer_name": membership_service.display_name(db, getattr(r, "market_id", None), r.buyer_id),
            "created_at": iso(r.created_at),
        }
        for r in reviews
    ]''')

# serialize_order — buyer_display برای همهٔ بیننده‌ها
src = src.replace('''        "buyer_note": order.buyer_note,
        "buyer": serialize_user(db.get(User, order.buyer_id)) if viewer in ("seller", "admin") else None,''',
'''        "buyer_note": order.buyer_note,
        "buyer_display": membership_service.display_name(db, order.market_id, order.buyer_id),
        "buyer": serialize_user(db.get(User, order.buyer_id)) if viewer in ("seller", "admin") else None,''')
src = src.replace('''def serialize_order(db: Session, order: Order, *, viewer: str = "buyer") -> dict:
    subs = db.query(SellerOrder).filter(SellerOrder.order_id == order.id).order_by(SellerOrder.id).all()''',
'''def serialize_order(db: Session, order: Order, *, viewer: str = "buyer") -> dict:
    from app.services import membership_service
    subs = db.query(SellerOrder).filter(SellerOrder.order_id == order.id).order_by(SellerOrder.id).all()''')
open(p, "w").write(src)
print("serializers.py: alias display ✓")

# ───────────────── ۲) مهاجرت — ستون memberships.alias ─────────────────
mig = '''"""اسم مستعار ساکنین در خرید و فروش — نسخهٔ ۱٫۱۲

Revision ID: d7f6a1b2c3d4
Revises: c3d5022e8811a
"""
import sqlalchemy as sa
from alembic import op

revision = "d7f6a1b2c3d4"
down_revision = "c3d5022e8811a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("memberships", sa.Column("alias", sa.String(60), nullable=True))


def downgrade() -> None:
    op.drop_column("memberships", "alias")
'''
with open(f"{BASE}/alembic/versions/d7f6a1b2c3d4_member_alias.py", "w") as f:
    f.write(mig)
print("migration d7f6a1b2c3d4 ✓")
print("PATCH-4 DONE")
