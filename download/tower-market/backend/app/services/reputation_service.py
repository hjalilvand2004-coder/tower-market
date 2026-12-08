"""سرویس اعتبار چندبعدی — محاسبهٔ نسخه‌دار، قابل توضیح و مقاوم در برابر سوءاستفاده.

قواعد محاسبهٔ ضروری (سند نیازمندی‌ها):
۱. مسئولیت واقعی تفکیک می‌شود — تأخیر تأمین‌کننده یا نمایندهٔ تحویل به فروشنده نسبت داده نمی‌شود.
۲. تعداد نمونه نمایش داده می‌شود — امتیاز ۹۵ از ۳ سفارش با ۹۵ از ۱۰۰ هم‌اعتبار نیست.
۳. روند زمانی مهم است — وزن رویداد با گذر زمان نیم‌میرود (نیم‌عمر قابل تنظیم).
۴. پروندهٔ باز تقصیر قطعی نیست — شکایت تا پیش از نتیجهٔ رسیدگی امتیاز منفی نمی‌سازد.
۵. امتیاز پایین با فعالیت کم اشتباه نمی‌شود — «داده ناکافی» جدا از «رتبهٔ ضعیف» است.
۶. ثبت دستی رویداد توسط مدیر فقط با مجوز CapabilityKey.score_adjustment، دلیل و ممیزی.
"""
import math
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.security import now_utc
from app.models import (AppealStatus, CapabilityGrant, CapabilityKey, PerformanceEvent,
                        ReputationDimension, ScoringPolicyVersion, ScoreAppeal, ScoreSnapshot,
                        ScoreStatus, User)

DIMENSIONS = [d.value for d in ReputationDimension]

# وزن نمونهٔ سند برای فروشندگی — نسخهٔ اولیه، باید در پایلوت بررسی شود
DEFAULT_SALES_WEIGHTS = {
    "on_time_delivery": 30,
    "completeness": 25,
    "satisfaction": 20,
    "inventory_accuracy": 15,
    "response_timeliness": 10,
}
DEFAULT_PARTICIPATION_WEIGHTS = {"survey_participation": 70, "proposal_contribution": 30}
DEFAULT_PURCHASE_WEIGHTS = {"order_commitment": 100}
DEFAULT_COOP_WEIGHTS = {"campaign_commitment": 60, "delivery_cooperation": 40}
DEFAULT_QUALIFICATION_WEIGHTS = {"training": 50, "qualification": 50}

METRIC_LABELS_FA = {
    "on_time_delivery": "تحویل به‌موقع (در محدودهٔ مسئولیت فروشنده)",
    "completeness": "کامل بودن و مطابقت سفارش",
    "satisfaction": "رضایت ساختاریافتهٔ خریداران",
    "inventory_accuracy": "دقت موجودی و پذیرش سفارش",
    "response_timeliness": "رعایت مهلت‌های پاسخ‌گویی",
    "order_commitment": "انجام تعهد سفارش و رعایت فرایند خرید",
    "campaign_commitment": "اجرای تعهد در کمپین خرید گروهی",
    "delivery_cooperation": "همکاری در تحویل",
    "survey_participation": "مشارکت داوطلبانه در نظرسنجی‌ها",
    "proposal_contribution": "مشارکت در پیشنهادها",
    "training": "تکمیل آموزش/گواهی",
    "qualification": "مدارک و تجربهٔ مرتبط",
}

EXCLUSION_LABELS_FA = {
    "supplier_delay": "تأخیر تأمین‌کننده (خارج از مسئولیت فروشنده)",
    "agent_delay": "تأخیر نمایندهٔ تحویل (خارج از مسئولیت فروشنده)",
    "minor_order": "خرید بسیار کوچک — اثر محدود روی ارتقا",
    "appeal_accepted": "مستثنا پس از پذیرش اعتراض",
    "open_case": "پروندهٔ باز — تا نتیجهٔ رسیدگی لحاظ نمی‌شود",
    "manual_admin": "مستثنا با تصمیم مستند مدیر",
}

BADGE_RULES = [
    # (شرط: min_score، min_samples، metric) — نشان‌ها حدود معنای شفاف دارند و جایگزین جدول رتبه‌بندی عمومی نیستند
    {"badge": "تحویل منظم", "metric": "on_time_delivery", "min_score": 90, "min_samples": 10,
     "meaning": "در بازهٔ اخیر، اکثر تحویل‌های درون‌مسئولیت او به‌موقع ثبت شده است."},
    {"badge": "پاسخ‌گوی منظم", "metric": "response_timeliness", "min_score": 90, "min_samples": 10,
     "meaning": "به پیام‌های ساختاریافته در مهلت مقرر پاسخ داده است."},
    {"badge": "موجودی دقیق", "metric": "inventory_accuracy", "min_score": 90, "min_samples": 10,
     "meaning": "پذیرش و موجودی ثبت‌شدهٔ او به‌ندرت مغایرت داشته است."},
]


def active_policy(db: Session, market_id: int, dimension: str) -> ScoringPolicyVersion:
    """سیاست فعال: مخصوص بازار، وگرنه پیش‌فرض سامانه؛ وگرنه ساخت نسخهٔ پیش‌فرض."""
    row = db.query(ScoringPolicyVersion).filter(
        ScoringPolicyVersion.market_id == market_id,
        ScoringPolicyVersion.dimension == dimension,
        ScoringPolicyVersion.is_active == True).first()  # noqa: E712
    if row is None:
        row = db.query(ScoringPolicyVersion).filter(
            ScoringPolicyVersion.market_id.is_(None),
            ScoringPolicyVersion.dimension == dimension,
            ScoringPolicyVersion.is_active == True).first()  # noqa: E712
    if row is None:
        row = ensure_default_policies(db, dimension)
    return row


def ensure_default_policies(db: Session, dimension: str | None = None) -> ScoringPolicyVersion:
    """نسخهٔ پیش‌فرض کل سامانه (idempotent) — وزن‌ها پیشنهادی سند و پس از پایلوت تغییر می‌کنند."""
    weights_map = {
        ReputationDimension.sales_performance: DEFAULT_SALES_WEIGHTS,
        ReputationDimension.purchase_performance: DEFAULT_PURCHASE_WEIGHTS,
        ReputationDimension.executive_cooperation: DEFAULT_COOP_WEIGHTS,
        ReputationDimension.collective_participation: DEFAULT_PARTICIPATION_WEIGHTS,
        ReputationDimension.professional_qualification: DEFAULT_QUALIFICATION_WEIGHTS,
    }
    wanted = [dimension] if dimension else DIMENSIONS
    for dim in wanted:
        exists = db.query(ScoringPolicyVersion).filter(
            ScoringPolicyVersion.market_id.is_(None),
            ScoringPolicyVersion.dimension == dim,
            ScoringPolicyVersion.is_active == True).first()  # noqa: E712
        if exists is not None:
            continue
        db.add(ScoringPolicyVersion(
            market_id=None, dimension=dim, version_label="1.9.0",
            title=f"سیاست امتیاز بُعد «{dim}» — نسخهٔ ۱٫۹ (پیش‌فرض سامانه)",
            weights=weights_map[ReputationDimension(dim)],
            window_days=90, recency_half_life_days=45, min_samples=5,
            min_order_rials=100_000, is_active=True))
    db.flush()
    return db.query(ScoringPolicyVersion).filter(
        ScoringPolicyVersion.market_id.is_(None),
        ScoringPolicyVersion.dimension == dimension,
        ScoringPolicyVersion.is_active == True).first()  # noqa: E712


def record_event(db: Session, market_id: int, user_id: int, dimension: str, metric_key: str,
                 value: int, *, order_id: int | None = None, counterparty_id: int | None = None,
                 excluded: bool = False, exclusion_reason: str | None = None,
                 note: str | None = None, source: str = "system",
                 recorded_by_id: int | None = None, occurred_at=None) -> PerformanceEvent:
    """ثبت رویداد عملکردی قابل استناد — idempotent برای هر (شاخص، سفارش)."""
    if dimension not in DIMENSIONS:
        raise ValidationError("بُعد اعتبار نامعتبر است")
    if not 0 <= value <= 100:
        raise ValidationError("مقدار رویداد باید بین ۰ تا ۱۰۰ باشد")
    if order_id is not None:
        dup = db.query(PerformanceEvent).filter(
            PerformanceEvent.market_id == market_id,
            PerformanceEvent.user_id == user_id,
            PerformanceEvent.metric_key == metric_key,
            PerformanceEvent.order_id == order_id).first()
        if dup is not None:
            return dup  # امتیاز مضاعف برای یک معامله ممنوع
    ev = PerformanceEvent(
        market_id=market_id, user_id=user_id, counterparty_id=counterparty_id,
        dimension=dimension, metric_key=metric_key, value=int(value),
        order_id=order_id, source=source, excluded=excluded,
        exclusion_reason=exclusion_reason, note=note, recorded_by_id=recorded_by_id,
        occurred_at=occurred_at or now_utc())
    db.add(ev)
    db.flush()
    return ev


def record_admin_event(db: Session, market_id: int, actor: User, *, user_id: int, dimension: str,
                       metric_key: str, value: int, reason: str,
                       order_id: int | None = None) -> PerformanceEvent:
    """رویداد دستی مدیر — نیازمند مجوز score_adjustment، دلیل و ممیزی؛ هیچ امتیاز خودکاری نیست."""
    from app.services import progression_service
    progression_service.require_capability(db, market_id, actor.id, CapabilityKey.score_adjustment)
    if not reason or len(reason.strip()) < 10:
        raise ValidationError("ثبت دلیل تفصیلی اصلاح دستی امتیاز الزامی است")
    ev = record_event(db, market_id, user_id, dimension, metric_key, value,
                      order_id=order_id, source="admin", recorded_by_id=actor.id,
                      note=reason.strip()[:300])
    from app.services import audit_service
    audit_service.log_action(db, action="reputation.manual_event", market_id=market_id,
                             actor=actor, entity_type="performance_event", entity_id=ev.id,
                             after={"user_id": user_id, "dimension": dimension,
                                    "metric": metric_key, "value": value, "reason": reason})
    return ev


def require_capability(db: Session, market_id: int, user_id: int, capability: CapabilityKey | str) -> CapabilityGrant:
    """(سازگاری) ارجاع به سرویس ارتقا — توان پرریسک فقط با انتصاب رسمی."""
    from app.services import progression_service
    return progression_service.require_capability(db, market_id, user_id, capability)


def compute_snapshot(db: Session, market_id: int, user_id: int, dimension: str) -> ScoreSnapshot:
    """محاسبهٔ نسخه‌دار امتیاز — قابل بازتولید؛ خروجی شامل عوامل، استثناها، روند و توضیح است."""
    policy = active_policy(db, market_id, dimension)
    now = now_utc()
    window_start = now - timedelta(days=policy.window_days)
    events = db.query(PerformanceEvent).filter(
        PerformanceEvent.market_id == market_id,
        PerformanceEvent.user_id == user_id,
        PerformanceEvent.dimension == dimension,
        PerformanceEvent.occurred_at >= window_start,
        PerformanceEvent.occurred_at <= now,
    ).order_by(PerformanceEvent.occurred_at).all()

    included = [e for e in events if not e.excluded]
    excluded = [e for e in events if e.excluded]

    # وزن‌دهی بازگشتی (روند زمانی): رویداد تازه‌تر وزن بیشتری دارد
    half_life = max(policy.recency_half_life_days, 1)
    weighted = {}
    for e in included:
        age_days = max((now - e.occurred_at).total_seconds() / 86400.0, 0.0)
        w = math.pow(0.5, age_days / half_life)
        weighted.setdefault(e.metric_key, []).append((e.value, w))

    weights = policy.weights or {}
    factors, num, den = [], 0.0, 0.0
    for metric, w in weights.items():
        vals = weighted.get(metric)
        if not vals:
            continue
        avg = sum(v for v, _ in vals) / len(vals)
        share = w * len(vals)  # وزن شاخص × تعداد مشاهدات
        num += avg * share
        den += share
        factors.append({"metric": metric, "label": METRIC_LABELS_FA.get(metric, metric),
                        "avg": round(avg, 1), "count": len(vals), "weight": w})

    score = int(round(num / den)) if den > 0 else None
    status = ScoreStatus.active
    if len(included) < policy.min_samples or score is None:
        status = ScoreStatus.insufficient_data
        score = None

    prev = db.query(ScoreSnapshot).filter(
        ScoreSnapshot.market_id == market_id, ScoreSnapshot.user_id == user_id,
        ScoreSnapshot.dimension == dimension, ScoreSnapshot.is_latest == True).first()  # noqa: E712
    trend = (score - prev.score) if (score is not None and prev is not None
                                     and prev.score is not None) else None

    # نشان‌های معتبر — با حدود معنای شفاف؛ جایگزین جدول رتبه‌بندی عمومی نیست
    badges = []
    if status == ScoreStatus.active:
        for rule in BADGE_RULES:
            f = next((x for x in factors if x["metric"] == rule["metric"]), None)
            if f and f["avg"] >= rule["min_score"] and f["count"] >= rule["min_samples"]:
                badges.append({"badge": rule["badge"], "meaning": rule["meaning"]})

    exc_groups = {}
    for e in excluded:
        key = e.exclusion_reason or "other"
        exc_groups[key] = exc_groups.get(key, 0) + 1
    exclusions = [{"reason": k, "label": EXCLUSION_LABELS_FA.get(k, k), "count": v}
                  for k, v in exc_groups.items()]

    snap = ScoreSnapshot(
        market_id=market_id, user_id=user_id, dimension=dimension,
        policy_version_id=policy.id, score=score, status=status,
        sample_count=len(events), included_count=len(included),
        excluded_count=len(excluded), window_start=window_start, window_end=now,
        trend_delta=trend, factors=factors, exclusions=exclusions,
        badges=badges or None,
        explanation=_explanation_fa(policy, status, score, factors, len(included), exclusions))
    if prev is not None:
        prev.is_latest = False
    db.add(snap)
    db.flush()
    return snap


def _explanation_fa(policy: ScoringPolicyVersion, status: str, score: int | None,
                    factors: list[dict], included: int, exclusions: list[dict]) -> str:
    parts = [f"بازهٔ ارزیابی {policy.window_days} روز اخیر با سیاست نسخهٔ {policy.version_label}."]
    if status == ScoreStatus.insufficient_data:
        parts.append(f"تعداد رویداد معتبر ({included}) کمتر از حد لازم ({policy.min_samples}) است؛ "
                     "پس وضعیت «دادهٔ ناکافی» است — معادل رتبهٔ ضعیف نیست و هیچ محدودیتی نمی‌سازد.")
    else:
        parts.append(f"امتیاز {score} از میانگین وزن‌دار {included} رویداد معتبر محاسبه شد؛ "
                     "رویدادهای تازه‌تر وزن بیشتری دارند.")
        if factors:
            top = sorted(factors, key=lambda f: -(f["avg"] * f["weight"] * f["count"]))[:2]
            parts.append("بیشترین اثر: " + "؛ ".join(f"{f['label']} ({f['avg']})" for f in top))
    if exclusions:
        parts.append("استثناها: " + "؛ ".join(f"{e['label']} ×{e['count']}" for e in exclusions))
    parts.append("این امتیاز بر حق سکونت، حق شرکت در نظرسنجی، اعتبار شکایت یا وزن رأی شما اثری ندارد.")
    return " ".join(parts)


def serialize_snapshot(snap: ScoreSnapshot, *, with_explanation: bool = True) -> dict:
    d = {
        "id": snap.id, "dimension": snap.dimension, "score": snap.score,
        "status": snap.status, "sample_count": snap.sample_count,
        "included_count": snap.included_count, "excluded_count": snap.excluded_count,
        "trend_delta": snap.trend_delta, "factors": snap.factors or [],
        "exclusions": snap.exclusions or [], "badges": snap.badges or [],
        "window_start": snap.window_start.isoformat() if snap.window_start else None,
        "window_end": snap.window_end.isoformat() if snap.window_end else None,
        "policy_version_id": snap.policy_version_id,
        "computed_at": snap.computed_at.isoformat(),
    }
    if with_explanation:
        d["explanation"] = snap.explanation
    return d


def latest_snapshots(db: Session, market_id: int, user_id: int) -> list[ScoreSnapshot]:
    return db.query(ScoreSnapshot).filter(
        ScoreSnapshot.market_id == market_id, ScoreSnapshot.user_id == user_id,
        ScoreSnapshot.is_latest == True).all()  # noqa: E712


def refresh_all_dimensions(db: Session, market_id: int, user_id: int) -> list[ScoreSnapshot]:
    return [compute_snapshot(db, market_id, user_id, d) for d in DIMENSIONS]


# ── اعتراض به امتیاز ──

def create_appeal(db: Session, market_id: int, user: User, *, body: str,
                  snapshot_id: int | None = None, event_id: int | None = None) -> ScoreAppeal:
    if not body or len(body.strip()) < 20:
        raise ValidationError("شرح اعتراض باید حداقل ۲۰ نویسه باشد")
    if snapshot_id is None and event_id is None:
        raise ValidationError("مبنای اعتراض (عکس امتیاز یا رویداد) الزامی است")
    if snapshot_id is not None:
        snap = db.get(ScoreSnapshot, snapshot_id)
        if snap is None or snap.user_id != user.id or snap.market_id != market_id:
            raise NotFound("عکس امتیاز یافت نشد")
    if event_id is not None:
        ev = db.get(PerformanceEvent, event_id)
        if ev is None or ev.user_id != user.id:
            raise NotFound("رویداد یافت نشد")
    a = ScoreAppeal(market_id=market_id, user_id=user.id, snapshot_id=snapshot_id,
                    event_id=event_id, body=body.strip())
    db.add(a)
    db.flush()
    return a


def decide_appeal(db: Session, actor: User, appeal: ScoreAppeal, *, decision: str,
                  note: str, exclude_event_ids: list[int] | None = None) -> ScoreAppeal:
    """پذیرش اعتراض → رویدادها مستثنا و امتیاز بازمحاسبه می‌شود؛ رد → با دلیل مستند."""
    if appeal.status != AppealStatus.open:
        raise Conflict("این اعتراض قبلاً رسیدگی شده است")
    if decision not in ("accepted", "rejected"):
        raise ValidationError("تصمیم نامعتبر است")
    appeal.status = decision
    appeal.resolution_note = note.strip()
    appeal.reviewed_by_id = actor.id
    appeal.reviewed_at = now_utc()
    if decision == "accepted":
        ids = exclude_event_ids or []
        if appeal.event_id is not None and appeal.event_id not in ids:
            ids.append(appeal.event_id)
        for eid in ids:
            ev = db.get(PerformanceEvent, eid)
            if ev is None or ev.user_id != appeal.user_id:
                continue
            ev.excluded = True
            ev.exclusion_reason = "appeal_accepted"
        appeal.excluded_event_ids = {"ids": ids}
        compute_snapshot(db, appeal.market_id, appeal.user_id, _dimension_of_event(db, ids, appeal))
    from app.services import audit_service
    audit_service.log_action(db, action=f"reputation.appeal_{decision}", market_id=appeal.market_id,
                             actor=actor, entity_type="score_appeal", entity_id=appeal.id,
                             after={"note": note})
    db.flush()
    return appeal


def _dimension_of_event(db: Session, ids: list[int], appeal: ScoreAppeal) -> str:
    for eid in ids:
        ev = db.get(PerformanceEvent, eid)
        if ev is not None:
            return ev.dimension
    if appeal.snapshot_id:
        snap = db.get(ScoreSnapshot, appeal.snapshot_id)
        if snap is not None:
            return snap.dimension
    return ReputationDimension.sales_performance


# ── تشخیص الگوی غیرعادی (فقط هشدار برای بررسی انسانی، نه حکم خودکار) ──

def fraud_review_flags(db: Session, market_id: int, user_id: int) -> list[dict]:
    """تشابه شبکه/دستگاه به‌تنهایی دلیل تقلب نیست؛ در برج استفادهٔ مشترک طبیعی است.
    فقط الگوی رأی/امتیاز متمرکز روی یک طرف برای بررسی انسانی هشدار می‌دهد."""
    from datetime import timedelta as td
    since = now_utc() - td(days=90)
    events = db.query(PerformanceEvent).filter(
        PerformanceEvent.market_id == market_id,
        PerformanceEvent.user_id == user_id,
        PerformanceEvent.dimension == ReputationDimension.sales_performance,
        PerformanceEvent.occurred_at >= since, PerformanceEvent.excluded == False).all()  # noqa: E712
    flags: list[dict] = []
    if len(events) >= 6:
        by_cp: dict[int | None, int] = {}
        for e in events:
            by_cp[e.counterparty_id] = by_cp.get(e.counterparty_id, 0) + 1
        top_cp, top_n = max(by_cp.items(), key=lambda kv: kv[1])
        if top_cp is not None and top_n / len(events) > 0.6:
            flags.append({"flag": "concentrated_counterparty", "ratio": round(top_n / len(events), 2),
                          "note": "بیش از ۶۰٪ رویدادهای اخیر از یک خریدار است؛ "
                                  "بررسی انسانی سفارش‌های صوری توصیه می‌شود."})
    return flags
