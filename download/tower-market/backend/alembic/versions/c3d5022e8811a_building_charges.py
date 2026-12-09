"""شارژ ماهانهٔ ساختمان و مالی برج — نسخهٔ ۱٫۱۱

جدول‌های جدید: charge_tariffs, charge_schedules, charge_assessments,
charge_payments, finance_accounts, finance_entries + ستون units.area_m2

Revision ID: c3d5022e8811a
Revises: b7e4019c5523
"""
import sqlalchemy as sa
from alembic import op

from app.core.db import Base

revision = "c3d5022e8811a"
down_revision = "b7e4019c5523"
branch_labels = None
depends_on = None

NEW_TABLES = ["charge_tariffs", "charge_schedules", "charge_assessments",
              "charge_payments", "finance_accounts", "finance_entries"]


def upgrade() -> None:
    import app.models  # noqa: F401 — ثبت مدل‌ها در متادیتا
    tables = [Base.metadata.tables[name] for name in NEW_TABLES]
    Base.metadata.create_all(bind=op.get_bind(), tables=tables)
    # متراژ واحد — پایهٔ محاسبهٔ شارژ به تفکیک باند متراژ
    op.add_column("units", sa.Column("area_m2", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("units", "area_m2")
    for name in reversed(NEW_TABLES):
        op.drop_table(name)
