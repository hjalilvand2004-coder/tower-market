"""داوری عرضه — تیم زمان‌دار، نسخه‌بندی تصمیم، رأی مستقل، تعارض منافع و اعتراض (v1.16).

داور «انتصاب زمان‌دار و پرونده‌محور» روی سازوکار نقش‌های فعلی است، نه نقش سراسری تازه؛
فقط پروندهٔ تخصیص‌یافته و دادهٔ لازم برای همان بررسی را می‌بیند. تصمیم به نسخهٔ عرضه،
نسخهٔ معیارها و شواهد همان زمان متصل است؛ کمبود داور یا پایان مهلت، تأیید خودکار نمی‌شود.
"""
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import TimestampMixin, UTCDateTime


class ReviewPanel(Base, TimestampMixin):
    """هیئت داوری یک برج — دامنهٔ دسته‌ای، نصاب، روش تصمیم و سقف پروندهٔ هم‌زمان."""
    __tablename__ = "review_panels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    scope_category_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    decision_mode: Mapped[str] = mapped_column(String(30), nullable=False)  # PanelDecisionMode
    quorum_min_votes: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    required_specialist_criteria: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    max_concurrent_cases: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    response_deadline_hours: Mapped[int] = mapped_column(Integer, default=96, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(Integer)


class ReviewPanelTerm(Base):
    """دورهٔ فعالیت تیم — پایان دوره: تخصیص جدید متوقف؛ پروندهٔ باز طبق رویهٔ مصوب می‌رود."""
    __tablename__ = "review_panel_terms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    panel_id: Mapped[int] = mapped_column(ForeignKey("review_panels.id"), index=True, nullable=False)
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    ends_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)  # PanelTermStatus
    note: Mapped[str | None] = mapped_column(Text)


class ReviewPanelMember(Base):
    """عضو هیئت برای یک دوره — فروشنده/ذی‌نفع/رقیب مستقیم در نتیجهٔ همان پرونده حق تصمیم ندارد."""
    __tablename__ = "review_panel_members"
    __table_args__ = (UniqueConstraint("panel_id", "user_id", "member_role",
                                       name="uq_panel_user_role"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    panel_id: Mapped[int] = mapped_column(ForeignKey("review_panels.id"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    member_role: Mapped[str] = mapped_column(String(30), nullable=False)  # PanelMemberRole
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    granted_by_id: Mapped[int | None] = mapped_column(Integer)


class ReviewRubricVersion(Base, TimestampMixin):
    """نسخهٔ فرم معیارها — معیار الزامی (blocking) با قیمت خوب جبران نمی‌شود."""
    __tablename__ = "review_rubric_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    criteria: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # [{"key","title","kind":"blocking|advisory","question"}]
    created_by_id: Mapped[int | None] = mapped_column(Integer)


class OfferReviewCase(Base, TimestampMixin):
    """پروندهٔ بررسی عرضه — به نسخهٔ مشخص عرضه و hash محتوای فروش همان زمان متصل است."""
    __tablename__ = "offer_review_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True, nullable=False)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True, nullable=False)
    offer_version_id: Mapped[int | None] = mapped_column(Integer)   # نسخهٔ فعال هنگام ثبت پرونده
    subject_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    path: Mapped[str] = mapped_column(String(20), nullable=False)   # ReviewPath
    status: Mapped[str] = mapped_column(String(20), default="submitted", nullable=False, index=True)
    panel_id: Mapped[int | None] = mapped_column(ForeignKey("review_panels.id"))
    rubric_version_id: Mapped[int | None] = mapped_column(Integer)
    requested_by_id: Mapped[int | None] = mapped_column(Integer)
    deadline: Mapped[datetime | None] = mapped_column(UTCDateTime())
    summary: Mapped[dict | None] = mapped_column(JSON)              # جمع‌بندی معیارها برای فروشنده
    decision_note: Mapped[str | None] = mapped_column(Text)
    manager_approval: Mapped[str | None] = mapped_column(String(20))  # pending|approved|returned
    manager_note: Mapped[str | None] = mapped_column(Text)
    manager_by_id: Mapped[int | None] = mapped_column(Integer)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    finalized_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class OfferReviewAssignment(Base):
    """تخصیص پرونده به عضو — داور فقط همین پرونده و دادهٔ لازم برای بررسی را می‌بیند."""
    __tablename__ = "offer_review_assignments"
    __table_args__ = (UniqueConstraint("case_id", "user_id", name="uq_case_assignee"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("offer_review_cases.id"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    member_role: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)  # AssignmentStatus
    conflict_declared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    conflict_note: Mapped[str | None] = mapped_column(Text)
    assigned_by_id: Mapped[int | None] = mapped_column(Integer)
    assigned_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)


class OfferReviewVote(Base):
    """رأی مستقل داور — ثبت رأی نهایی تکراری در یک تخصیص مجاز نیست."""
    __tablename__ = "offer_review_votes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("offer_review_cases.id"), index=True, nullable=False)
    assignment_id: Mapped[int] = mapped_column(ForeignKey("offer_review_assignments.id"),
                                               index=True, nullable=False)
    vote: Mapped[str] = mapped_column(String(20), nullable=False)   # ReviewVoteChoice
    criteria_results: Mapped[dict | None] = mapped_column(JSON)     # {"safety": "pass|fail|na", ...}
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)


class OfferReviewDecision(Base):
    """تصمیم جمع‌بندی‌شده — با نصاب، شواهد و نسخهٔ معیارهای همان زمان ثبت می‌شود."""
    __tablename__ = "offer_review_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("offer_review_cases.id"), index=True, nullable=False)
    outcome: Mapped[str] = mapped_column(String(20), nullable=False)  # ReviewOutcome
    quorum_required: Mapped[int] = mapped_column(Integer, nullable=False)
    quorum_valid: Mapped[int] = mapped_column(Integer, nullable=False)
    rationale: Mapped[str | None] = mapped_column(Text)
    rubric_version_id: Mapped[int | None] = mapped_column(Integer)
    decided_by_id: Mapped[int | None] = mapped_column(Integer)
    decided_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    is_overridden: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # با اعتراض


class OfferReviewAppeal(Base, TimestampMixin):
    """اعتراض فروشنده به تصمیم عرضه — از اختلاف پس از خرید متمایز؛ بازبینی مستقل."""
    __tablename__ = "offer_review_appeals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("offer_review_cases.id"), index=True, nullable=False)
    appellant_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False)  # AppealStatus
    resolution: Mapped[str | None] = mapped_column(Text)
    overturned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resolved_by_id: Mapped[int | None] = mapped_column(Integer)
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
