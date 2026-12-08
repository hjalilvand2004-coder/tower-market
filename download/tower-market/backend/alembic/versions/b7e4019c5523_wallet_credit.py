"""کیف پول و اعتبار خرید نسخهٔ ۱٫۱۰ — wallet_accounts, wallet_topups, wallet_transactions

Revision ID: b7e4019c5523
Revises: a91f22c4d710
Create Date: 2026-12-08

ساخت از روی متادیتای مدل‌ها — هم‌ماندگار با AUTO_CREATE_TABLES توسعه و پرتیبل.
"""
from alembic import op

from app.core.db import Base

revision = "b7e4019c5523"
down_revision = "a91f22c4d710"
branch_labels = None
depends_on = None

NEW_TABLES = ["wallet_accounts", "wallet_topups", "wallet_transactions"]


def upgrade() -> None:
    import app.models  # noqa: F401 — ثبت همهٔ مدل‌ها در متادیتا
    tables = [Base.metadata.tables[name] for name in NEW_TABLES]
    Base.metadata.create_all(bind=op.get_bind(), tables=tables)


def downgrade() -> None:
    for name in reversed(NEW_TABLES):
        op.drop_table(name)
