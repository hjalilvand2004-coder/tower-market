"""سرویس نظرسنجی و مشارکت جمعی — چهار نوع مشارکت، محرمانگی روشن، گزارش شفاف.

- رأی تکراری با قید یکتایی دیتابیس + کنترل تراکنش جلوگیری می‌شود (IntegrityError → خطای دوستانه).
- ناشناس: برگهٔ رأی هیچ شناسهٔ کاربری ندارد؛ جدول مشارکت فقط برای ضد رأی مضاعف است
  و با پاسخ‌ها join نمی‌شود؛ توکن ویرایش فقط نزد رأی‌دهنده می‌ماند.
- نتیجهٔ نظرسنجی مشورتی هرگز خودکار مصوبه نمی‌شود؛ بستن حلقه با اقدام پس از نظرسنجی.
- حفاظت جامعهٔ کوچک: گروه زیر حد نصاب نمایش منتشر نمی‌شود؛ زمان دقیق رأی افراد
  هیچ‌گاه در گزارش نیست؛ متن پاسخ‌ها فقط پس از بررسی مسئول منتشر می‌شود.
- رأی‌گیری رسمی: نتیجه تا پایان + انتشار دستی پنهان می‌ماند تا بر رأی‌دهنده‌های بعدی اثر نگذارد.
"""
import secrets
from collections import defaultdict
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (Membership, MembershipStatus, PerformanceEvent,
                        ReputationDimension, Survey, SurveyBallot, SurveyEligibleVoter,
                        SurveyFollowupAction, SurveyParticipation, SurveyQuestion,
                        SurveyResponse, SurveyResultSnapshot, SurveyStatus, User)
from app.services import audit_service, notification_service, reputation_service

KIND_LABELS_FA = {
    "consultative": "نظرسنجی مشورتی",
    "prioritization": "اولویت‌بندی",
    "interest_declaration": "اعلام علاقه‌مندی",
    "formal_vote": "رأی‌گیری رسمی",
}
CONF_LABELS_FA = {
    "identified": "پاسخ مشخص — هویت برای مخاطبان تعیین‌شده قابل مشاهده است",
    "confidential": "محرمانه — هویت فقط برای اشخاص مجاز (با ممیزی) قابل مشاهده است",
    "anonymous": "ناشناس — ارتباط هویت و پاسخ در معماری سامانه تفکیک می‌شود",
}
FOLLOWUP_LABELS_FA = {
    "under_review": "در حال بررسی",
    "accepted": "پذیرفته‌شده",
    "pilot": "اجرای آزمایشی",
    "implemented": "اجراشده",
    "rejected": "ردشده با دلیل",
    "stopped": "متوقف‌شده با دلیل",
}


def create_survey(db: Session, market_id: int, creator: User, *, kind: str, title: str,
                  purpose: str, description: str, confidentiality: str = "identified",
                  unit_based: bool = False, allow_edit_until_end: bool = True,
                  live_results: bool = False, quorum_percent: int | None = None,
                  min_group_size: int = 5, questions: list[dict] | None = None) -> Survey:
    if kind not in KIND_LABELS_FA:
        raise ValidationError("نوع نظرسنجی نامعتبر است")
    if confidentiality not in CONF_LABELS_FA:
        raise ValidationError("حالت محرمانگی نامعتبر است")
    if not title.strip() or not purpose.strip() or not description.strip():
        raise ValidationError("عنوان، هدف و توضیح بی‌طرفانه الزامی است")
    if kind == "formal_vote" and not unit_based and quorum_percent is None:
        raise ValidationError("رأی‌گیری رسمی باید قاعدهٔ واحد (واحد مسکونی) یا حد نصاب روشن داشته باشد")
    if live_results and kind == "formal_vote":
        raise ValidationError("برای رأی‌گیری رسمی، نتیجهٔ زنده خاموش است تا بر رأی‌های بعدی اثر نگذارد")
    if not (1 <= min_group_size <= 50):
        raise ValidationError("حد گروه کوچک بین ۱ تا ۵۰")
    s = Survey(market_id=market_id, kind=kind, title=title.strip()[:200],
               purpose=purpose.strip()[:300], description=description.strip(),
               confidentiality=confidentiality, unit_based=unit_based,
               allow_edit_until_end=allow_edit_until_end, live_results=live_results,
               quorum_percent=quorum_percent, min_group_size=min_group_size,
               status=SurveyStatus.draft, created_by_id=creator.id)
    db.add(s)
    db.flush()
    for i, q in enumerate(questions or []):
        qtype = q.get("qtype", "single_choice")
        if qtype not in {"single_choice", "multi_choice", "ranking", "text"}:
            raise ValidationError("نوع سؤال نامعتبر است")
        opts = [{"key": o["key"], "label": o["label"]} for o in (q.get("options") or [])]
        if qtype in ("single_choice", "multi_choice", "ranking") and len(opts) < 2:
            raise ValidationError("سؤال گزینه‌ای به حداقل دو گزینه نیاز دارد")
        db.add(SurveyQuestion(survey_id=s.id, position=i, qtype=qtype,
                              prompt=q["prompt"][:400],
                              options=opts or None,
                              allow_no_opinion=q.get("allow_no_opinion", True),
                              is_required=q.get("is_required", True)))
    db.flush()
    audit_service.log_action(db, action="survey.create", market_id=market_id, actor=creator,
                             entity_type="survey", entity_id=s.id,
                             after={"kind": kind, "confidentiality": confidentiality})
    return s


def open_survey(db: Session, actor: User, survey: Survey, *, hours: int = 168) -> Survey:
    """باز کردن نظرسنجی + تثبیت فهرست واجدان شرایط در همین لحظه."""
    if survey.status != SurveyStatus.draft:
        raise Conflict("این نظرسنجی قبلاً باز شده است")
    if not db.query(SurveyQuestion).filter(SurveyQuestion.survey_id == survey.id).count():
        raise Conflict("نظرسنجی بدون سؤال باز نمی‌شود")
    members = db.query(Membership).filter(
        Membership.market_id == survey.market_id,
        Membership.status == MembershipStatus.active).all()
    if not members:
        raise Conflict("هیچ عضو فعالی برای تثبیت جامعهٔ واجد شرایط وجود ندارد")
    for m in members:
        db.add(SurveyEligibleVoter(survey_id=survey.id, user_id=m.user_id,
                                   unit_id=m.unit_id,
                                   unit_number=(m.unit.unit_number if m.unit else None)))
    survey.status = SurveyStatus.open
    survey.starts_at = now_utc()
    survey.ends_at = now_utc() + timedelta(hours=hours)
    db.flush()
    audit_service.log_action(db, action="survey.open", market_id=survey.market_id, actor=actor,
                             entity_type="survey", entity_id=survey.id,
                             after={"eligible": len(members), "ends_at": survey.ends_at.isoformat()})
    return survey


def close_survey(db: Session, actor: User, survey: Survey) -> Survey:
    if survey.status != SurveyStatus.open:
        raise Conflict("فقط نظرسنجی باز قابل بستن است")
    survey.status = SurveyStatus.closed
    survey.ends_at = min(survey.ends_at, now_utc()) if survey.ends_at else now_utc()
    db.flush()
    audit_service.log_action(db, action="survey.close", market_id=survey.market_id, actor=actor,
                             entity_type="survey", entity_id=survey.id)
    return survey


def _eligible(db: Session, survey: Survey, user_id: int) -> SurveyEligibleVoter:
    v = db.query(SurveyEligibleVoter).filter(
        SurveyEligibleVoter.survey_id == survey.id,
        SurveyEligibleVoter.user_id == user_id).first()
    if v is None:
        raise PermissionDenied("شما در فهرست تثبیت‌شدهٔ واجدان شرایط این نظرسنجی نیستید")
    return v


def cast_vote(db: Session, survey: Survey, user: User, *, answers: list[dict],
              unit_number_override: str | None = None) -> dict:
    """ثبت رأی — ضد رأی مضاعف با قید یکتایی؛ ناشناس با توکن؛ ویرایش تا پایان (در صورت مجوز)."""
    if survey.status != SurveyStatus.open:
        raise Conflict("نظرسنجی در بازهٔ رأی‌گیری نیست")
    if survey.ends_at and survey.ends_at < now_utc():
        survey.status = SurveyStatus.closed
        db.flush()
        raise Conflict("مهلت رأی‌گیری به پایان رسیده است")
    eligible = _eligible(db, survey, user.id)
    questions = {q.id: q for q in db.query(SurveyQuestion).filter(
        SurveyQuestion.survey_id == survey.id).all()}
    if not questions:
        raise Conflict("این نظرسنجی سؤال ندارد")
    # سؤال تکراری در پاسخ‌ها ممنوع
    qids = [a.get("question_id") for a in answers]
    if len(qids) != len(set(qids)):
        raise ValidationError("هر سؤال فقط یک پاسخ می‌پذیرد")
    for a in answers:
        q = questions.get(a.get("question_id"))
        if q is None:
            raise NotFound("سؤال یافت نشد")
        _validate_answer(q, a)
    missing_required = [q.prompt for q in questions.values()
                        if q.is_required and q.id not in qids]
    if missing_required:
        raise ValidationError("پاسخ سؤال الزامی داده نشده: " + "، ".join(missing_required[:3]))

    token = None
    if survey.confidentiality == "anonymous":
        # ناشناس: برگه بدون شناسهٔ کاربر؛ فقط توکن تصادفی که نزد خود رأی‌دهنده می‌ماند
        token = secrets.token_urlsafe(24)
        ballot = SurveyBallot(survey_id=survey.id, voter_user_id=None,
                              unit_id=None, voter_token=token)
    else:
        unit_id = eligible.unit_id if survey.unit_based else None
        if survey.unit_based and unit_id is None:
            raise Conflict("این نظرسنجی واحد‌محور است؛ واحد مسکونی شما در پروفایل ثبت نشده است")
        ballot = SurveyBallot(survey_id=survey.id, voter_user_id=user.id, unit_id=unit_id)
    # ضد رأی مضاعف در سطح دیتابیس (برگه + مشارکت) — کل تراکنش یکجا
    try:
        db.add(ballot)
        db.flush()
        for a in answers:
            q = questions[a["question_id"]]
            db.add(SurveyResponse(ballot_id=ballot.id, survey_id=survey.id, question_id=q.id,
                                  answer=_clean_answer(q, a),
                                  no_opinion=bool(a.get("no_opinion")),
                                  text_approved=None if q.qtype != "text" else False))
        db.flush()
        # جدول مشارکت با برگه join نمی‌شود؛ فقط برای جلوگیری از رأی مضاعف است
        db.add(SurveyParticipation(survey_id=survey.id, user_id=user.id))
        db.flush()
    except IntegrityError as exc:  # noqa: PERF203
        db.rollback()
        if survey.unit_based:
            raise Conflict("قبلاً به‌نمایندگی این واحد مسکونی رأی ثبت شده است") from exc
        raise Conflict("شما قبلاً در این نظرسنجی رأی داده‌اید") from exc

    # سابقهٔ مشارکت جمعی — نمایش سابقه است، نه افزایش قدرت رأی یا امتیاز اجتماعی
    reputation_service.record_event(
        db, survey.market_id, user.id, ReputationDimension.collective_participation,
        "survey_participation", 100, note=f"مشارکت در نظرسنجی #{survey.id}")

    if survey.kind in ("interest_declaration", "prioritization"):
        _notify_admins(db, survey, "علاقه‌مندی/اولویت جدید ثبت شد")
    edit_allowed = survey.allow_edit_until_end and (
        survey.confidentiality != "anonymous" or token is not None)
    return {"ballot_id": ballot.id, "voter_token": token,
            "edit_allowed": edit_allowed,
            "ends_at": survey.ends_at.isoformat() if survey.ends_at else None}


def _validate_answer(q: SurveyQuestion, a: dict) -> None:
    if a.get("no_opinion"):
        if not q.allow_no_opinion:
            raise ValidationError("گزینهٔ «نظری ندارم» برای این سؤال فعال نیست")
        return
    ans = a.get("answer")
    if q.qtype == "text":
        if not isinstance(ans, dict) or not isinstance(ans.get("text"), str) or not ans["text"].strip():
            raise ValidationError("پاسخ متنی خالی است")
        if len(ans["text"]) > 1000:
            raise ValidationError("پاسخ متنی حداکثر ۱۰۰۰ نویسه است")
        return
    opts = q.options or []
    keys = {o["key"] for o in opts}
    if q.qtype in ("single_choice", "multi_choice"):
        chosen = [ans.get("choice")] if q.qtype == "single_choice" else (ans.get("choices") or [])
        if not chosen:
            raise ValidationError("انتخاب گزینه الزامی است")
        if q.qtype == "single_choice" and len(chosen) != 1:
            raise ValidationError("این سؤال تک‌انتخابی است")
        if any(c not in keys for c in chosen):
            raise ValidationError("گزینهٔ نامعتبر")
    elif q.qtype == "ranking":
        rank = ans.get("ranking") or []
        if sorted(rank) != sorted(keys):
            raise ValidationError("رتبه‌بندی باید شامل همهٔ گزینه‌ها باشد")


def _clean_answer(q: SurveyQuestion, a: dict) -> dict:
    if a.get("no_opinion"):
        return {"no_opinion": True}
    ans = a.get("answer")
    if q.qtype == "text":
        return {"text": ans["text"].strip()[:1000]}
    if q.qtype == "single_choice":
        return {"choice": ans["choice"]}
    if q.qtype == "multi_choice":
        return {"choices": list(dict.fromkeys(ans["choices"]))}
    return {"ranking": list(ans["ranking"])}


def edit_vote(db: Session, survey: Survey, user: User, *, answers: list[dict],
              voter_token: str | None = None) -> dict:
    """ویرایش پاسخ تا پایان نظرسنجی — ناشناس با توکن، مشخص با هویت."""
    if survey.status != SurveyStatus.open:
        raise Conflict("ویرایش فقط در بازهٔ رأی‌گیری ممکن است")
    if not survey.allow_edit_until_end:
        raise Conflict("ویرایش پاسخ در این نظرسنجی مجاز نیست")
    if survey.ends_at and survey.ends_at < now_utc():
        raise Conflict("مهلت ویرایش به پایان رسیده است")
    if survey.confidentiality == "anonymous":
        if not voter_token:
            raise PermissionDenied("برای ویرایش پاسخ ناشناس، توکن رأی لازم است")
        ballot = db.query(SurveyBallot).filter(
            SurveyBallot.survey_id == survey.id,
            SurveyBallot.voter_token == voter_token).first()
        if ballot is None:
            raise NotFound("برگهٔ رأی با این توکن یافت نشد")
    else:
        _eligible(db, survey, user.id)
        ballot = db.query(SurveyBallot).filter(
            SurveyBallot.survey_id == survey.id,
            SurveyBallot.voter_user_id == user.id).first()
        if ballot is None:
            raise NotFound("رأیی از شما ثبت نشده است")
    questions = {q.id: q for q in db.query(SurveyQuestion).filter(
        SurveyQuestion.survey_id == survey.id).all()}
    for a in answers:
        q = questions.get(a.get("question_id"))
        if q is None:
            raise NotFound("سؤال یافت نشد")
        _validate_answer(q, a)
    for a in answers:
        q = questions[a["question_id"]]
        resp = db.query(SurveyResponse).filter(
            SurveyResponse.ballot_id == ballot.id,
            SurveyResponse.question_id == q.id).first()
        payload = _clean_answer(q, a)
        if resp is None:
            db.add(SurveyResponse(ballot_id=ballot.id, survey_id=survey.id, question_id=q.id,
                                  answer=payload, no_opinion=bool(a.get("no_opinion")),
                                  text_approved=None if q.qtype != "text" else False))
        else:
            resp.answer = payload
            resp.no_opinion = bool(a.get("no_opinion"))
            if q.qtype == "text":
                resp.text_approved = False  # ویرایش متن، بازبینی انتشار را ریست می‌کند
    ballot.edited_at = now_utc()
    db.flush()
    return {"ok": True, "ballot_id": ballot.id}


def my_ballot(db: Session, survey: Survey, user: User, voter_token: str | None = None) -> dict | None:
    q = db.query(SurveyBallot).filter(SurveyBallot.survey_id == survey.id)
    if survey.confidentiality == "anonymous":
        if not voter_token:
            return None
        q = q.filter(SurveyBallot.voter_token == voter_token)
    else:
        q = q.filter(SurveyBallot.voter_user_id == user.id)
    ballot = q.first()
    if ballot is None:
        return None
    rows = db.query(SurveyResponse).filter(SurveyResponse.ballot_id == ballot.id).all()
    return {"ballot_id": ballot.id,
            "answers": [{"question_id": r.question_id, "answer": r.answer,
                         "no_opinion": r.no_opinion} for r in rows],
            "submitted_at": ballot.submitted_at.isoformat(),
            "edited_at": ballot.edited_at.isoformat() if ballot.edited_at else None}


def results_view(db: Session, survey: Survey, *, requester: User | None = None) -> dict:
    """نمای نتیجه — حفاظت جامعهٔ کوچک + پنهان‌سازی تا انتشار + بدون زمان دقیق رأی."""
    eligible_n = db.query(SurveyEligibleVoter).filter(
        SurveyEligibleVoter.survey_id == survey.id).count()
    participants = db.query(SurveyParticipation).filter(
        SurveyParticipation.survey_id == survey.id).count()
    ballots = db.query(SurveyBallot).filter(SurveyBallot.survey_id == survey.id).all()
    voted_units = len({b.unit_id for b in ballots if survey.unit_based and b.unit_id is not None})
    total_units = db.query(SurveyEligibleVoter).filter(
        SurveyEligibleVoter.survey_id == survey.id,
        SurveyEligibleVoter.unit_id.isnot(None)).count() if survey.unit_based else 0

    if survey.unit_based:
        participation_pct = round(100 * voted_units / total_units, 1) if total_units else None
    else:
        participation_pct = round(100 * participants / eligible_n, 1) if eligible_n else None
    quorum_ok = (participation_pct is not None and survey.quorum_percent is not None
                 and participation_pct >= survey.quorum_percent)

    can_publish = (survey.status in (SurveyStatus.closed, SurveyStatus.published)
                   or (survey.live_results and survey.status == SurveyStatus.open))
    published = db.query(SurveyResultSnapshot).filter(
        SurveyResultSnapshot.survey_id == survey.id,
        SurveyResultSnapshot.is_published == True).first()  # noqa: E712
    show_breakdown = bool(published) or can_publish
    if not show_breakdown:
        # نتیجه تا انتشار پنهان — نتیجهٔ زنده می‌تواند بر رأی‌های بعدی اثر بگذارد
        return {"survey_id": survey.id, "status": survey.status,
                "eligible": eligible_n, "participants": participants if not survey.unit_based else None,
                "units_voted": voted_units if survey.unit_based else None,
                "total_units": total_units if survey.unit_based else None,
                "participation_percent": participation_pct,
                "quorum_percent": survey.quorum_percent, "quorum_reached": quorum_ok,
                "results_hidden": True,
                "hidden_note": "نتیجه تا پایان رأی‌گیری و انتشار رسمی پنهان می‌ماند تا بر رأی‌های بعدی اثر نگذارد.",
                "ends_at": survey.ends_at.isoformat() if survey.ends_at else None}

    respondents = participants if not survey.unit_based else voted_units
    small_group = respondents < survey.min_group_size
    questions = db.query(SurveyQuestion).filter(
        SurveyQuestion.survey_id == survey.id).order_by(SurveyQuestion.position).all()
    q_results = []
    for q in questions:
        responses = db.query(SurveyResponse).filter(SurveyResponse.question_id == q.id).all()
        n = len([r for r in responses if not r.no_opinion])
        item = {"question_id": q.id, "prompt": q.prompt, "qtype": q.qtype,
                "respondents": n, "no_opinion_count": len([r for r in responses if r.no_opinion])}
        if q.qtype == "text":
            approved = [r.answer["text"] for r in responses
                        if not r.no_opinion and r.text_approved and r.answer.get("text")]
            item["published_texts"] = [] if (small_group or not published) else approved[:20]
            item["texts_pending_review"] = n - len(approved)
        elif small_group:
            item["suppressed"] = True
        elif q.qtype in ("single_choice", "multi_choice"):
            counts = defaultdict(int)
            for r in responses:
                if r.no_opinion:
                    continue
                chosen = [r.answer["choice"]] if "choice" in r.answer else r.answer.get("choices", [])
                for c in chosen:
                    counts[c] += 1
            labels = {o["key"]: o["label"] for o in (q.options or [])}
            item["options"] = [{"key": k, "label": labels.get(k, k),
                                "count": counts.get(k, 0),
                                "percent": round(100 * counts.get(k, 0) / n, 1) if n else 0}
                               for k in labels]
        elif q.qtype == "ranking":
            rank_sum = defaultdict(int)
            for r in responses:
                if r.no_opinion:
                    continue
                for pos, key in enumerate(r.answer.get("ranking", []), start=1):
                    rank_sum[key] += pos
            labels = {o["key"]: o["label"] for o in (q.options or [])}
            item["ranking"] = [{"key": k, "label": labels.get(k, k),
                                "avg_rank": round(rank_sum.get(k, 0) / n, 2) if n else None}
                               for k in labels]
        q_results.append(item)

    # روند مشارکت در طول زمان — فقط سبد تجمیعی روزانه، بدون زمان دقیق افراد
    trend = {}
    if published and not survey.unit_based:
        day_counts: dict[str, int] = defaultdict(int)
        for b in ballots:
            day_counts[b.submitted_at.date().isoformat()] += 1
        trend = dict(sorted(day_counts.items())[-30:])

    return {"survey_id": survey.id, "status": survey.status,
            "eligible": eligible_n, "participants": participants,
            "units_voted": voted_units if survey.unit_based else None,
            "total_units": total_units if survey.unit_based else None,
            "participation_percent": participation_pct,
            "quorum_percent": survey.quorum_percent, "quorum_reached": quorum_ok,
            "min_group_size": survey.min_group_size,
            "small_group_suppressed": small_group,
            "small_group_note": ("تعداد پاسخ‌دهندگان کمتر از حد لازم برای نمایش عمومی است؛ "
                                 "تفکیک گزینه‌ها برای حفاظت از ناشناسی منتشر نمی‌شود.")
                                 if small_group else None,
            "questions": q_results, "trend": trend,
            "ends_at": survey.ends_at.isoformat() if survey.ends_at else None}


def publish_results(db: Session, actor: User, survey: Survey, *, approve_texts: bool = True) -> SurveyResultSnapshot:
    """انتشار رسمی نتیجه — متن‌های متنی پیش از انتشار بررسی/تصویب می‌شوند."""
    if survey.status not in (SurveyStatus.closed, SurveyStatus.open):
        raise Conflict("نتیجه فقط پس از بستن نظرسنجی منتشر می‌شود")
    if survey.status == SurveyStatus.open:
        close_survey(db, actor, survey)
    if approve_texts:
        db.query(SurveyResponse).filter(
            SurveyResponse.survey_id == survey.id,
            SurveyResponse.text_approved == False).update(  # noqa: E712
            {"text_approved": True}, synchronize_session=False)
    payload = results_view(db, survey, requester=actor)
    old = db.query(SurveyResultSnapshot).filter(
        SurveyResultSnapshot.survey_id == survey.id).all()
    for o in old:
        o.is_published = False
    snap = SurveyResultSnapshot(survey_id=survey.id, payload=payload, is_published=True,
                                published_at=now_utc(), computed_by_id=actor.id)
    db.add(snap)
    survey.status = SurveyStatus.published
    survey.results_published_at = now_utc()
    db.flush()
    audit_service.log_action(db, action="survey.publish_results", market_id=survey.market_id,
                             actor=actor, entity_type="survey", entity_id=survey.id)
    return snap


def upsert_followup(db: Session, actor: User, survey: Survey, *, status: str, summary: str,
                    limitation_note: str | None = None, owner_user_id: int | None = None,
                    budget_note: str | None = None, timeline_note: str | None = None,
                    report: str | None = None) -> SurveyFollowupAction:
    """بستن حلقهٔ مشارکت — نتیجهٔ مشورتی خودکار مصوبه نیست؛ تصمیم و مسئول پیگیری مستند ثبت می‌شود."""
    if status not in FOLLOWUP_LABELS_FA:
        raise ValidationError("وضعیت اقدام نامعتبر است")
    if not summary.strip():
        raise ValidationError("خلاصهٔ تصمیم الزامی است")
    row = db.query(SurveyFollowupAction).filter(
        SurveyFollowupAction.survey_id == survey.id).first()
    history = list(row.history or []) if row is not None else []
    if row is not None:
        history.append({"at": now_utc().isoformat(), "status": row.status,
                        "summary": row.summary[:300], "by_user_id": row.updated_by_id})
        row.status = status
        row.summary = summary.strip()
        row.updated_by_id = actor.id
    else:
        row = SurveyFollowupAction(survey_id=survey.id, status=status, summary=summary.strip(),
                                   updated_by_id=actor.id, history=[])
        db.add(row)
    row.history = history  # «پیشنهاد تا اقدام» با مسیر زمانی قابل‌پیگیری (v1.15)
    row.limitation_note = (limitation_note or "").strip() or None
    row.owner_user_id = owner_user_id
    row.budget_note = (budget_note or "").strip()[:300] or None
    row.timeline_note = (timeline_note or "").strip()[:300] or None
    row.report = (report or "").strip() or None
    db.flush()
    # اعلان غیرفوری به رأی‌دهندگان واجد شرایط — از ساعات سکوت پیروی می‌کند (v1.15)
    voter_ids = [v.user_id for v in db.query(SurveyEligibleVoter).filter(
        SurveyEligibleVoter.survey_id == survey.id).all()]
    if voter_ids:
        notification_service.notify(
            db, voter_ids, type="survey.followup",
            title=f"نتیجهٔ نظرخواهی «{survey.title[:60]}» به‌روزرسانی شد",
            body=f"وضعیت اقدام: {FOLLOWUP_LABELS_FA.get(status, status)} — {summary.strip()[:140]}",
            market_id=survey.market_id,
            payload={"survey_id": survey.id, "followup_id": row.id, "status": status})
    audit_service.log_action(db, action="survey.followup", market_id=survey.market_id,
                             actor=actor, entity_type="survey_followup", entity_id=row.id,
                             after={"status": status})
    return row


def get_followup(db: Session, survey_id: int) -> SurveyFollowupAction | None:
    return db.query(SurveyFollowupAction).filter(
        SurveyFollowupAction.survey_id == survey_id).first()


def serialize_survey(db: Session, s: Survey, *, with_results: bool = False,
                     requester: User | None = None) -> dict:
    q_count = db.query(SurveyQuestion).filter(SurveyQuestion.survey_id == s.id).count()
    d = {"id": s.id, "kind": s.kind, "kind_label": KIND_LABELS_FA.get(s.kind, s.kind),
         "title": s.title, "purpose": s.purpose, "description": s.description,
         "status": s.status, "confidentiality": s.confidentiality,
         "confidentiality_label": CONF_LABELS_FA.get(s.confidentiality),
         "unit_based": s.unit_based, "allow_edit_until_end": s.allow_edit_until_end,
         "live_results": s.live_results, "quorum_percent": s.quorum_percent,
         "starts_at": s.starts_at.isoformat() if s.starts_at else None,
         "ends_at": s.ends_at.isoformat() if s.ends_at else None,
         "results_published_at": s.results_published_at.isoformat() if s.results_published_at else None,
         "question_count": q_count}
    if with_results:
        d["results"] = results_view(db, s, requester=requester)
        f = get_followup(db, s.id)
        if f is not None:
            d["followup"] = {"status": f.status, "status_label": FOLLOWUP_LABELS_FA.get(f.status, f.status),
                             "summary": f.summary, "limitation_note": f.limitation_note,
                             "budget_note": f.budget_note, "timeline_note": f.timeline_note,
                             "report": f.report}
    return d


def _notify_admins(db: Session, survey: Survey, text: str) -> None:
    from app.models import MarketRole, RoleAssignment
    admins = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == survey.market_id,
        RoleAssignment.role == MarketRole.market_admin,
        RoleAssignment.is_active == True).all()  # noqa: E712
    for a in admins:
        notification_service.notify(db, a.user_id, type="survey", market_id=survey.market_id,
                                    title=f"نظرسنجی «{survey.title}»", body=text)
