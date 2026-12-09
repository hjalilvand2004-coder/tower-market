"""اسم مستعار ساکنین در خرید و فروش — نسخهٔ ۱٫۱۲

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
