"""نظرسنجی و مشارکت جمعی برج — نسخهٔ ۱٫۹.

اصول طراحی:
- چهار نوع مشارکت از هم تفکیک می‌شوند (مشورتی/اولویت‌بندی/علاقه‌مندی/رأی رسمی)؛
  نتیجهٔ نظرسنجی مشورتی هرگز خودکار مصوبهٔ الزام‌آور نیست — بستن حلقهٔ مشارکت
  با «اقدام پس از نظرسنجی» (SurveyFollowupAction) انجام می‌شود.
- حق رأی به سطح فروشندگی یا امتیاز عملکرد وابسته نیست؛ فهرست واجدان شرایط در
  شروع تثبیت می‌شود (eligibility snapshot) تا تغییر عضویت رأی مضاعف نسازد.
- رأی تکراری با قید یکتایی در دیتابیس و کنترل تراکنش جلوگیری می‌شود.
- محرمانگی سه حالت روشن دارد (مشخص/محرمانه/ناشناس)؛ حالت محرمانه هرگز
  «کاملاً ناشناس» معرفی نمی‌شود. برای ناشناس، ارتباط هویت↔پاسخ تفکیک می‌شود:
  جدول مشارکت فقط برای جلوگیری از رأی مضاعف است و با پاسخ‌ها join نمی‌شود؛
  برگهٔ رأی ناشناس فقط توکن تصادفی دارد.
- حفاظت در جامعهٔ کوچک: گزارش تفکیکی زیر حد نصاب نمایش منتشر نمی‌شود، زمان دقیق
  رأی افراد نمایش داده نمی‌شود و پاسخ متنی پیش از انتشار بررسی می‌شود.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.security import now_utc
from app.models.base import TimestampMixin, UTCDateTime
from app.models.enums import (FollowupStatus, SurveyConfidentiality, SurveyKind,
                              SurveyQuestionType, SurveyStatus)


class Survey(Base, TimestampMixin):
    """نظرسنجی — عنوان، هدف و توضیح بی‌طرفانه الزامی است."""
    __tablename__ = "surveys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False, index=True)  # SurveyKind
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    purpose: Mapped[str] = mapped_column(String(300), nullable=False)          # هدف — بدون جهت‌گیری
    description: Mapped[str] = mapped_column(Text, nullable=False)             # توضیح بی‌طرفانه
    status: Mapped[str] = mapped_column(String(20), default=SurveyStatus.draft, nullable=False, index=True)

    confidentiality: Mapped[str] = mapped_column(String(20), default=SurveyConfidentiality.identified, nullable=False)
    unit_based: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # واحد مشارکت: هر واحد مسکونی
    eligibility_rule: Mapped[str] = mapped_column(String(40), default="active_members", nullable=False)
    allow_edit_until_end: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    live_results: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # نتیجهٔ زنده برای حساس/رسمی خاموش
    quorum_percent: Mapped[int | None] = mapped_column(Integer)               # حد نصاب در صورت وجود
    min_group_size: Mapped[int] = mapped_column(Integer, default=5, nullable=False)  # حفاظت جامعهٔ کوچک

    starts_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    ends_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    results_published_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    created_by_id: Mapped[int] = mapped_column(Integer, nullable=False)


class SurveyQuestion(Base):
    """سؤال نظرسنجی — تک‌انتخابی/چندانتخابی/رتبه‌بندی/متن + امکان «نظری ندارم»."""
    __tablename__ = "survey_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    survey_id: Mapped[int] = mapped_column(ForeignKey("surveys.id"), index=True, nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    qtype: Mapped[str] = mapped_column(String(20), nullable=False)   # SurveyQuestionType
    prompt: Mapped[str] = mapped_column(String(400), nullable=False)
    options: Mapped[dict | None] = mapped_column(JSON)               # [{key,label}] برای انواع گزینه‌ای
    allow_no_opinion: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SurveyEligibleVoter(Base):
    """عکس لحظه‌ای واجدان شرایط هنگام باز شدن نظرسنجی — تغییر عضویت بعدی اثری ندارد."""
    __tablename__ = "survey_eligible_voters"
    __table_args__ = (UniqueConstraint("survey_id", "user_id", name="uq_survey_voter"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    survey_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    unit_id: Mapped[int | None] = mapped_column(Integer)
    unit_number: Mapped[str | None] = mapped_column(String(30))      # عکس شمارهٔ واحد هنگام تثبیت
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class SurveyParticipation(Base):
    """ثبت مشارکت برای جلوگیری از رأی مضاعف — با برگهٔ رأی join نمی‌شود و
    در گزارش‌ها فقط به‌صورت تعداد تجمیعی استفاده می‌شود."""
    __tablename__ = "survey_participations"
    __table_args__ = (UniqueConstraint("survey_id", "user_id", name="uq_survey_participation"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    survey_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)


class SurveyBallot(Base, TimestampMixin):
    """برگهٔ رأی — برای نظرسنجی ناشناس فقط توکن تصادفی دارد (بدون شناسهٔ کاربر)."""
    __tablename__ = "survey_ballots"
    __table_args__ = (
        # رأی تکراری: هر واجد شرایط یک برگه؛ برای واحد‌محور هر واحد یک برگه
        UniqueConstraint("survey_id", "voter_user_id", name="uq_ballot_user"),
        UniqueConstraint("survey_id", "unit_id", name="uq_ballot_unit"),
        UniqueConstraint("survey_id", "voter_token", name="uq_ballot_token"),
        Index("ix_ballot_survey", "survey_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    survey_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    voter_user_id: Mapped[int | None] = mapped_column(Integer, index=True)   # ناشناس = null
    unit_id: Mapped[int | None] = mapped_column(Integer, index=True)         # رأی واحد‌محور
    voter_token: Mapped[str | None] = mapped_column(String(60))              # ناشناس: توکن ویرایش پاسخ (نزد سامانه به هویت متصل نیست)
    submitted_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    edited_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class SurveyResponse(Base):
    """پاسخ به هر سؤال — بدون زمان دقیق رأی در نمایش عمومی؛ متن فقط با بررسی منتشر می‌شود."""
    __tablename__ = "survey_responses"
    __table_args__ = (
        UniqueConstraint("ballot_id", "question_id", name="uq_ballot_question"),
        Index("ix_response_question", "question_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ballot_id: Mapped[int] = mapped_column(ForeignKey("survey_ballots.id"), index=True, nullable=False)
    survey_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    question_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    answer: Mapped[dict] = mapped_column(JSON, nullable=False)   # {choice}|{choices[]}|{ranking[]}|{text}
    no_opinion: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    text_approved: Mapped[bool | None] = mapped_column(Boolean)  # پاسخ متنی: فقط با بررسی مسئول منتشر می‌شود


class SurveyResultSnapshot(Base):
    """عکس نتیجهٔ نظرسنجی هنگام انتشار — شفاف، تجمیعی و محافظت‌شده."""
    __tablename__ = "survey_result_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    survey_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)  # مشارکت، نمودارها، روند، حد نصاب، محدودیت‌ها
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    computed_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now_utc, nullable=False)
    computed_by_id: Mapped[int | None] = mapped_column(Integer)


class SurveyFollowupAction(Base, TimestampMixin):
    """بستن حلقهٔ مشارکت — پس از پایان نظرسنجی، مدیریت موظف است یکی از وضعیت‌ها را ثبت کند."""
    __tablename__ = "survey_followup_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    survey_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=FollowupStatus.under_review, nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)                # خلاصهٔ نتیجه و تصمیم
    limitation_note: Mapped[str | None] = mapped_column(Text)                 # محدودیت‌های داده
    owner_user_id: Mapped[int | None] = mapped_column(Integer)                # مسئول پیگیری
    budget_note: Mapped[str | None] = mapped_column(String(300))
    timeline_note: Mapped[str | None] = mapped_column(String(300))
    report: Mapped[str | None] = mapped_column(Text)                          # گزارش نتیجهٔ اجرا
    # تاریخچهٔ تغییرات تصمیم — «پیشنهاد تا اقدام» قابل‌پیگیری (v1.15)
    history: Mapped[list | None] = mapped_column(JSON, default=list)
    updated_by_id: Mapped[int | None] = mapped_column(Integer)
