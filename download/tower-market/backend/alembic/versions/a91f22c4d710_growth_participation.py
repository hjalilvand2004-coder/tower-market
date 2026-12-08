"""رشد و مشارکت نسخهٔ ۱٫۹ — جداول اعتبار چندبعدی، ارتقای نقش و نظرسنجی

جدول‌های جدید:
  اعتبار: scoring_policy_versions, performance_events, score_snapshots, score_appeals
  ارتقا:  role_level_policies, promotion_applications, promotion_reviews,
          capability_grants, training_completions, qualification_records
  نظرسنجی: surveys, survey_questions, survey_eligible_voters, survey_participations,
           survey_ballots, survey_responses, survey_result_snapshots, survey_followup_actions

Revision ID: a91f22c4d710
Revises: 1d53a29f3d2b
Create Date: 2026-12-08

ساخت از روی متادیتای مدل‌ها — هم‌ماندگار با AUTO_CREATE_TABLES توسعه و پرتیبل.
"""
from alembic import op

from app.core.db import Base

revision = "a91f22c4d710"
down_revision = "1d53a29f3d2b"
branch_labels = None
depends_on = None

NEW_TABLES = [
    "scoring_policy_versions", "performance_events", "score_snapshots", "score_appeals",
    "role_level_policies", "promotion_applications", "promotion_reviews", "capability_grants",
    "training_completions", "qualification_records",
    "surveys", "survey_questions", "survey_eligible_voters", "survey_participations",
    "survey_ballots", "survey_responses", "survey_result_snapshots", "survey_followup_actions",
]


def upgrade() -> None:
    import app.models  # noqa: F401 — ثبت همهٔ مدل‌ها در متادیتا
    tables = [Base.metadata.tables[name] for name in NEW_TABLES]
    Base.metadata.create_all(bind=op.get_bind(), tables=tables)


def downgrade() -> None:
    for name in reversed(NEW_TABLES):
        op.drop_table(name)
