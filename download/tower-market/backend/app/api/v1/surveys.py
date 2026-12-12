"""API نظرسنجی و مشارکت جمعی — ساخت، باز کردن با تثبیت واجدان، رأی ضد مضاعف، نتیجهٔ محافظت‌شده."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.serializers import iso
from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member, require_market_admin
from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.models import Survey, SurveyResponse, SurveyStatus, User
from app.models.survey import SurveyBallot, SurveyQuestion
from app.services import governance_service, survey_service
from app.services import feature_service  # کنترل قابلیت مشارکت (v1.16)

router = APIRouter(tags=["surveys"])


@router.get("/markets/{market_id}/surveys")
def list_surveys(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    rows = db.query(Survey).filter(
        Survey.market_id == market_id,
        Survey.status.in_([SurveyStatus.open, SurveyStatus.closed, SurveyStatus.published]),
    ).order_by(Survey.id.desc()).all()
    return {"items": [survey_service.serialize_survey(db, s) for s in rows]}


@router.get("/markets/{market_id}/surveys/{survey_id}")
def survey_detail(market_id: int, survey_id: int, voter_token: str | None = None,
                  db: Session = Depends(get_db), user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    if s.status == SurveyStatus.draft:
        raise NotFound("نظرسنجی یافت نشد")  # پیش‌نویس فقط برای سازنده معنا دارد
    d = survey_service.serialize_survey(db, s)
    questions = db.query(SurveyQuestion).filter(
        SurveyQuestion.survey_id == s.id).order_by(SurveyQuestion.position).all()
    d["questions"] = [{"id": q.id, "position": q.position, "qtype": q.qtype, "prompt": q.prompt,
                       "options": q.options, "allow_no_opinion": q.allow_no_opinion,
                       "is_required": q.is_required} for q in questions]
    d["my_ballot"] = survey_service.my_ballot(db, s, user, voter_token=voter_token)
    d["results"] = survey_service.results_view(db, s, requester=user)
    d["kinds_note"] = ("نتیجهٔ نظرسنجی مشورتی الزام‌آور نیست؛ تصمیم و اقدام پس از نظرسنجی "
                       "در همین صفحه ثبت و منتشر می‌شود.")
    return d


class QuestionIn(BaseModel):
    qtype: str = Field(pattern="^(single_choice|multi_choice|ranking|text)$")
    prompt: str
    options: list[dict] | None = None
    allow_no_opinion: bool = True
    is_required: bool = True


class SurveyIn(BaseModel):
    kind: str = Field(pattern="^(consultative|prioritization|interest_declaration|formal_vote)$")
    title: str = Field(min_length=5, max_length=200)
    purpose: str = Field(min_length=5, max_length=300)
    description: str = Field(min_length=20)
    confidentiality: str = Field(default="identified",
                                 pattern="^(identified|confidential|anonymous)$")
    unit_based: bool = False
    allow_edit_until_end: bool = True
    live_results: bool = False
    quorum_percent: int | None = Field(default=None, ge=1, le=100)
    min_group_size: int = Field(default=5, ge=1, le=50)
    questions: list[QuestionIn]


@router.post("/markets/{market_id}/surveys")
def create_survey(market_id: int, payload: SurveyIn, db: Session = Depends(get_db),
                  user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    require_active_member(market_id=market_id, db=db, user=user)
    feature_service.assert_op_allowed(
        db, market_id, "participation.create_survey",
        role=feature_service.user_market_role(db, market_id, user))
    s = survey_service.create_survey(
        db, market_id, user, kind=payload.kind, title=payload.title, purpose=payload.purpose,
        description=payload.description, confidentiality=payload.confidentiality,
        unit_based=payload.unit_based, allow_edit_until_end=payload.allow_edit_until_end,
        live_results=payload.live_results, quorum_percent=payload.quorum_percent,
        min_group_size=payload.min_group_size,
        questions=[q.model_dump() for q in payload.questions])
    db.commit()
    return {"id": s.id, "status": s.status}


@router.post("/markets/{market_id}/surveys/{survey_id}/open")
def open_survey(market_id: int, survey_id: int, hours: int = 168,
                db: Session = Depends(get_db), user: CurrentUser = None,
                _a: None = Depends(require_market_admin)):
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    survey_service.open_survey(db, user, s, hours=hours)
    db.commit()
    return {"id": s.id, "status": s.status, "ends_at": iso(s.ends_at),
            "note": "فهرست واجدان شرایط در همین لحظه تثبیت شد."}


@router.post("/markets/{market_id}/surveys/{survey_id}/close")
def close_survey(market_id: int, survey_id: int, db: Session = Depends(get_db),
                 user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    survey_service.close_survey(db, user, s)
    db.commit()
    return {"id": s.id, "status": s.status}


class VoteIn(BaseModel):
    answers: list[dict]
    voter_token: str | None = None


@router.post("/markets/{market_id}/surveys/{survey_id}/vote")
def vote(market_id: int, survey_id: int, payload: VoteIn, db: Session = Depends(get_db),
         user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    res = survey_service.cast_vote(db, s, user, answers=payload.answers)
    db.commit()
    return res


@router.put("/markets/{market_id}/surveys/{survey_id}/vote")
def edit_vote(market_id: int, survey_id: int, payload: VoteIn, db: Session = Depends(get_db),
              user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    res = survey_service.edit_vote(db, s, user, answers=payload.answers,
                                   voter_token=payload.voter_token)
    db.commit()
    return res


@router.get("/markets/{market_id}/surveys/{survey_id}/results")
def survey_results(market_id: int, survey_id: int, db: Session = Depends(get_db),
                   user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    return survey_service.results_view(db, s, requester=user)


@router.post("/markets/{market_id}/surveys/{survey_id}/publish-results")
def publish_results(market_id: int, survey_id: int, approve_texts: bool = True,
                    db: Session = Depends(get_db), user: CurrentUser = None,
                    _a: None = Depends(require_market_admin)):
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    snap = survey_service.publish_results(db, user, s, approve_texts=approve_texts)
    db.commit()
    return {"snapshot_id": snap.id, "status": s.status,
            "published_at": iso(snap.published_at)}


# ── بررسی متن‌های متنی پیش از انتشار + مشاهدهٔ محرمانه با ممیزی ──

@router.get("/markets/{market_id}/admin/surveys/{survey_id}/text-responses")
def text_responses(market_id: int, survey_id: int, db: Session = Depends(get_db),
                   user: CurrentUser = None, _a: None = Depends(require_market_admin)):
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    rows = db.query(SurveyResponse).filter(
        SurveyResponse.survey_id == s.id,
        SurveyResponse.text_approved == False).all()  # noqa: E712
    items = []
    for r in rows:
        txt = (r.answer or {}).get("text", "")
        if not txt:
            continue
        items.append({"response_id": r.id, "text": txt, "no_opinion": r.no_opinion,
                      "note": "هویت پاسخ‌دهنده نمایش داده نمی‌شود؛ فقط متن برای بررسی انتشار است."})
    return {"items": items,
            "privacy_note": "پاسخ متنی حاوی اطلاعات شخصی پیش از انتشار بررسی می‌شود."}


class TextDecisionIn(BaseModel):
    approve: bool


@router.post("/markets/{market_id}/admin/surveys/{survey_id}/text-responses/{response_id}/decision")
def decide_text(market_id: int, survey_id: int, response_id: int, payload: TextDecisionIn,
                db: Session = Depends(get_db), user: CurrentUser = None,
                _a: None = Depends(require_market_admin)):
    r = db.get(SurveyResponse, response_id)
    if r is None or r.survey_id != survey_id:
        raise NotFound("پاسخ یافت نشد")
    r.text_approved = payload.approve
    db.commit()
    return {"response_id": r.id, "text_approved": r.text_approved}


@router.get("/markets/{market_id}/admin/surveys/{survey_id}/responses")
def confidential_responses(market_id: int, survey_id: int, reason: str,
                           db: Session = Depends(get_db), user: CurrentUser = None,
                           _a: None = Depends(require_market_admin)):
    """مشاهدهٔ پاسخ‌های مشخص/محرمانه — فقط با دلیل عملیاتی و ممیزی مشاهده.
    نظرسنجی ناشناس: پاسخ فردی هرگز قابل مشاهده نیست (ساختار جدول اجازهٔ join نمی‌دهد)."""
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    if s.confidentiality == "anonymous":
        raise PermissionDenied("این نظرسنجی ناشناس است؛ پاسخ فردی در هیچ شرایطی قابل مشاهده نیست")
    governance_service.log_sensitive_access(db, user, market_id, "survey_responses", s.id,
                                            reason=reason)
    rows = db.query(SurveyResponse).filter(SurveyResponse.survey_id == s.id).all()
    ballots = {b.id: b for b in db.query(SurveyBallot).filter(
        SurveyBallot.survey_id == s.id).all()}
    items = []
    for r in rows:
        b = ballots.get(r.ballot_id)
        items.append({"response_id": r.id, "question_id": r.question_id, "answer": r.answer,
                      "no_opinion": r.no_opinion,
                      "voter_user_id": b.voter_user_id if b else None,
                      "unit_number": None, "submitted_at": iso(b.submitted_at) if b else None})
    db.commit()
    return {"items": items,
            "audit_note": "مشاهدهٔ شما با دلیل ثبت شد (ممیزی مشاهدهٔ اطلاعات حساس)."}


# ── اقدام پس از نظرسنجی — بستن حلقهٔ مشارکت ──

class FollowupIn(BaseModel):
    status: str = Field(pattern="^(under_review|accepted|pilot|implemented|rejected|stopped)$")
    summary: str = Field(min_length=10)
    limitation_note: str | None = None
    owner_user_id: int | None = None
    budget_note: str | None = None
    timeline_note: str | None = None
    report: str | None = None


@router.get("/markets/{market_id}/surveys/{survey_id}/followup")
def get_followup(market_id: int, survey_id: int, db: Session = Depends(get_db),
                 user: CurrentUser = None):
    require_active_member(market_id=market_id, db=db, user=user)
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    f = survey_service.get_followup(db, s.id)
    if f is None:
        return {"status": None,
                "note": "مدیریت موظف است پس از پایان نظرسنجی یکی از وضعیت‌ها را ثبت کند: "
                        "در حال بررسی / پذیرفته‌شده / اجرای آزمایشی / اجراشده / ردشده با دلیل / متوقف‌شده با دلیل."}
    return {"status": f.status, "summary": f.summary, "limitation_note": f.limitation_note,
            "budget_note": f.budget_note, "timeline_note": f.timeline_note, "report": f.report,
            # مسیر زمانی «پیشنهاد تا اقدام» — بدون شناسایی رأی‌دهنده (v1.15)
            "history": [{"at": h.get("at"), "status": h.get("status"),
                         "summary": h.get("summary")} for h in (f.history or [])],
            "updated_at": (f.updated_at.isoformat() if getattr(f, "updated_at", None) else None)}


@router.put("/markets/{market_id}/surveys/{survey_id}/followup")
def put_followup(market_id: int, survey_id: int, payload: FollowupIn,
                 db: Session = Depends(get_db), user: CurrentUser = None,
                 _a: None = Depends(require_market_admin)):
    s = db.get(Survey, survey_id)
    if s is None or s.market_id != market_id:
        raise NotFound("نظرسنجی یافت نشد")
    row = survey_service.upsert_followup(
        db, user, s, status=payload.status, summary=payload.summary,
        limitation_note=payload.limitation_note, owner_user_id=payload.owner_user_id,
        budget_note=payload.budget_note, timeline_note=payload.timeline_note,
        report=payload.report)
    db.commit()
    return {"id": row.id, "status": row.status}
