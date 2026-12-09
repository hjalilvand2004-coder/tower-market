"""سرویس شارژ ماهانهٔ ساختمان — تعرفهٔ متراژی، تولید خودکار دوره‌ای، پرداخت و گزارش.

قواعد:
- قبض شارژ به‌ازای هر واحد × هر دوره یکتاست (قید یکتای دیتابیس) — تولید تکراری هیچ ردیفی نمی‌سازد.
- تعرفهٔ هر واحد از باند متراژِ شامل متراژ واحد انتخاب می‌شود (مطمئن‌ترین باند = باند باریک‌تر).
- پرداخت از کیف پول فقط از موجودی نقدی (خرید اعتباری مخصوص سفارش‌های بازار است)؛
  دِین اتمیک در سطح SQL — اگر موجودی کافی نباشد هیچ تغییری ثبت نمی‌شود.
- پرداخت جزئی مجاز است؛ وضعیت قبض: unpaid → partial → paid.
- ثبت پرداخت نقدی و ابطال قبض فقط توسط مدیر برج یا حسابدار و با ممیزی کامل.
"""
import secrets
from datetime import date, timedelta

from sqlalchemy import func, update
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, PermissionDenied, ValidationError
from app.core.jalali import period_label as jalali_period_label
from app.core.security import now_utc
from app.models import (AssessmentStatus, ChargeAssessment, ChargeMethod, ChargePayment,
                        ChargeSchedule, ChargeSource, ChargeTariff, Membership,
                        MembershipStatus, TariffMode, Unit, User, WalletTxKind)
from app.services import audit_service, notification_service, wallet_service

MIN_ASSESS_AMOUNT = 10_000  # حداقل مبلغ قبض


# ── تعرفه ──

def resolve_tariff(db: Session, market_id: int, area_m2: int | None) -> ChargeTariff | None:
    """باند متراژی شامل متراژ واحد — باریک‌ترین باند مطمئن‌تر است."""
    if area_m2 is None:
        return None
    bands = db.query(ChargeTariff).filter(
        ChargeTariff.market_id == market_id, ChargeTariff.is_active == True,  # noqa: E712
        ChargeTariff.min_area_m2 <= area_m2,
        (ChargeTariff.max_area_m2.is_(None)) | (ChargeTariff.max_area_m2 >= area_m2),
    ).all()
    if not bands:
        return None
    return min(bands, key=lambda t: ((t.max_area_m2 or 10**9) - t.min_area_m2))


def compute_amount(tariff: ChargeTariff, area_m2: int) -> int:
    if tariff.mode == TariffMode.per_m2:
        return int(tariff.amount_rials * area_m2)
    return tariff.amount_rials


# ── تولید قبض دوره ──

def generate_period(db: Session, market_id: int, period_label: str, *, actor: User | None = None,
                    due_days: int = 10, source: str = ChargeSource.manual) -> dict:
    """صدور قبض شارژ همهٔ واحدهای دارای متراژ برای یک دوره — ایدمپوتنت."""
    if not period_label or len(period_label.split("-")) != 2:
        raise ValidationError("برچسب دوره نامعتبر است (قالب: 1405-01)")
    units = db.query(Unit).filter(Unit.market_id == market_id).order_by(Unit.unit_number).all()
    created, skipped_existing, skipped_no_tariff = 0, 0, []
    due = now_utc().date() + timedelta(days=due_days)
    for u in units:
        exists = db.query(ChargeAssessment).filter(
            ChargeAssessment.market_id == market_id, ChargeAssessment.unit_id == u.id,
            ChargeAssessment.period_label == period_label).first()
        if exists is not None:
            skipped_existing += 1
            continue
        area = u.area_m2 or 0
        tariff = resolve_tariff(db, market_id, area if area > 0 else None)
        if tariff is None or area <= 0:
            skipped_no_tariff.append(u.unit_number)
            continue
        amount = compute_amount(tariff, area)
        if amount < MIN_ASSESS_AMOUNT:
            skipped_no_tariff.append(f"{u.unit_number} (مبلغ نامعتبر)")
            continue
        db.add(ChargeAssessment(
            market_id=market_id, unit_id=u.id, period_label=period_label,
            amount_rials=amount, status=AssessmentStatus.unpaid, due_date=due,
            source=source, area_m2_snapshot=area, tariff_title_snapshot=tariff.title,
            created_by_id=actor.id if actor else None))
        created += 1
    db.flush()
    if actor:
        audit_service.log_action(db, action="charge.generate_period", market_id=market_id,
                                 actor=actor, entity_type="charge_period", entity_id=0,
                                 after={"period": period_label, "created": created,
                                        "skipped_existing": skipped_existing,
                                        "skipped_no_tariff": skipped_no_tariff})
    return {"period": period_label, "created": created,
            "skipped_existing": skipped_existing, "skipped_no_tariff": skipped_no_tariff}


def get_or_create_schedule(db: Session, market_id: int) -> ChargeSchedule:
    s = db.query(ChargeSchedule).filter(ChargeSchedule.market_id == market_id).first()
    if s is None:
        s = ChargeSchedule(market_id=market_id)
        db.add(s)
        db.flush()
    return s


def auto_generate_due(db: Session) -> list[dict]:
    """job دوره‌ای: تولید خودکار شارژ ماهانهٔ همهٔ برج‌ها طبق زمان‌بندی (روز اول ماه و غیره)."""
    today = now_utc().date()
    current = jalali_period_label(today)
    results = []
    for s in db.query(ChargeSchedule).filter(ChargeSchedule.enabled == True).all():  # noqa: E712
        if today.day < s.day_of_month or s.last_period == current:
            continue
        res = generate_period(db, s.market_id, current, due_days=s.due_days, source=ChargeSource.auto)
        s.last_period = current
        results.append({"market_id": s.market_id, **res})
    db.flush()
    return results


# ── پرداخت ──

def _remaining(a: ChargeAssessment) -> int:
    return max(a.amount_rials - a.paid_rials, 0)


def _apply_payment(db: Session, a: ChargeAssessment, amount: int, method: str, *,
                   payer_user_id: int | None, ref: str | None, note: str | None = None,
                   wallet_tx_id: int | None = None, actor: User | None = None) -> ChargePayment:
    p = ChargePayment(
        market_id=a.market_id, assessment_id=a.id, unit_id=a.unit_id,
        payer_user_id=payer_user_id, amount_rials=amount, method=method,
        ref=ref, wallet_tx_id=wallet_tx_id, created_by_id=actor.id if actor else None,
        note=note)
    db.add(p)
    a.paid_rials += amount
    a.status = AssessmentStatus.paid if a.paid_rials >= a.amount_rials else AssessmentStatus.partial
    db.flush()
    return p


def pay_charge(db: Session, a: ChargeAssessment, payer: User, *, method: str,
               simulate: str | None = None, ip: str | None = None) -> dict:
    """پرداخت شارژ توسط ساکن — کل مبلغ باقیمانده از کیف پول یا درگاه آزمایشی."""
    if a.status == AssessmentStatus.void:
        raise Conflict("این قبض ابطال شده است")
    if a.status == AssessmentStatus.paid:
        raise Conflict("این قبض قبلاً تسویه شده است")
    m = db.query(Membership).filter(
        Membership.market_id == a.market_id, Membership.user_id == payer.id,
        Membership.status == MembershipStatus.active).first()
    if m is None or m.unit_id != a.unit_id:
        raise PermissionDenied("فقط ساکنِ همین واحد می‌تواند این قبض را بپردازد")

    amount = _remaining(a)
    if amount < 1:
        raise Conflict("مبلغ باقیمانده نامعتبر است")

    if method == ChargeMethod.wallet:
        res = wallet_service.spend_from_balance(
            db, a.market_id, payer, amount_rials=amount,
            kind=WalletTxKind.charge,
            note=f"پرداخت شارژ دورهٔ {a.period_label} — واحد {a.unit_id}")
        p = _apply_payment(db, a, amount, ChargeMethod.wallet, payer_user_id=payer.id,
                           ref=f"CHTX-{secrets.token_hex(6).upper()}", wallet_tx_id=res["tx_id"])
    elif method == ChargeMethod.gateway:
        if simulate == "fail":
            raise Conflict("پرداخت ناموفق بود (شبیه‌سازی)")
        p = _apply_payment(db, a, amount, ChargeMethod.gateway, payer_user_id=payer.id,
                           ref=f"CHGW-{secrets.token_hex(8).upper()}")
    else:
        raise ValidationError("روش پرداخت نامعتبر است")

    notification_service.notify(
        db, payer.id, type="charge.paid", market_id=a.market_id,
        title="پرداخت شارژ ثبت شد",
        body=f"شارژ دورهٔ {a.period_label} به مبلغ {amount:,} ریال پرداخت شد."
        if a.status == AssessmentStatus.paid else
        f"{amount:,} ریال از شارژ دورهٔ {a.period_label} پرداخت شد؛ باقیمانده: {_remaining(a):,} ریال.")
    audit_service.log_action(db, action="charge.pay", market_id=a.market_id, actor=payer,
                             entity_type="charge_assessment", entity_id=a.id,
                             after={"amount_rials": amount, "method": method}, ip=ip)
    db.flush()
    return {"payment_id": p.id, "paid_rials": amount, "assessment_status": a.status,
            "remaining_rials": _remaining(a), "method": method}


def register_cash_payment(db: Session, officer: User, a: ChargeAssessment, *, amount_rials: int,
                          note: str | None = None, ip: str | None = None) -> dict:
    """ثبت پرداخت نقدی/کارتی شارژ توسط مدیر برج یا حسابدار (پرداخت حضوری ساکن)."""
    if a.status == AssessmentStatus.void:
        raise Conflict("این قبض ابطال شده است")
    if a.status == AssessmentStatus.paid:
        raise Conflict("این قبض قبلاً تسویه شده است")
    if amount_rials <= 0 or amount_rials > _remaining(a):
        raise ValidationError(f"مبلغ باید بین ۱ و {_remaining(a):,} ریال باشد")
    p = _apply_payment(db, a, amount_rials, ChargeMethod.cash, payer_user_id=None,
                       ref=f"CASH-{secrets.token_hex(4).upper()}", note=note, actor=officer)
    audit_service.log_action(db, action="charge.register_cash", market_id=a.market_id,
                             actor=officer, entity_type="charge_assessment", entity_id=a.id,
                             after={"amount_rials": amount_rials, "note": note}, ip=ip)
    db.flush()
    return {"payment_id": p.id, "paid_rials": amount_rials,
            "assessment_status": a.status, "remaining_rials": _remaining(a)}


def void_assessment(db: Session, officer: User, a: ChargeAssessment, *, reason: str,
                    ip: str | None = None) -> dict:
    """ابطال قبض — فقط اگر هیچ پرداختی روی آن نباشد (پرداخت‌شده‌ها با بازگشت وجه جداگانه)."""
    if a.paid_rials > 0:
        raise Conflict("قبض دارای پرداخت است؛ ابتدا بازگشت وجه را انجام دهید")
    if len(reason.strip()) < 10:
        raise ValidationError("ثبت دلیل ابطال الزامی است")
    a.status = AssessmentStatus.void
    a.voided_at = now_utc()
    a.void_reason = reason.strip()[:300]
    audit_service.log_action(db, action="charge.void", market_id=a.market_id, actor=officer,
                             entity_type="charge_assessment", entity_id=a.id,
                             after={"reason": a.void_reason}, ip=ip)
    db.flush()
    return {"id": a.id, "status": a.status}


# ── گزارش‌ها ──

def _unit_label(db: Session, u: Unit) -> dict:
    m = db.query(Membership).filter(
        Membership.market_id == u.market_id, Membership.unit_id == u.id,
        Membership.status == MembershipStatus.active).first()
    return {"unit_id": u.id, "unit_number": u.unit_number, "block": u.block,
            "area_m2": u.area_m2 or 0,
            "resident_name": (m.full_name if m and m.full_name else None)}


def unit_balance(db: Session, market_id: int, unit_id: int) -> dict:
    """تراز واحد: بدهی = مجموع باقیماندهٔ قبض‌ها؛ بستانکار = اضافه‌پرداخت (منفی شدن بدهی)."""
    rows = db.query(ChargeAssessment).filter(
        ChargeAssessment.market_id == market_id, ChargeAssessment.unit_id == unit_id,
        ChargeAssessment.status != AssessmentStatus.void).all()
    assessed = sum(r.amount_rials for r in rows)
    paid = sum(r.paid_rials for r in rows)
    debt = max(assessed - paid, 0)
    credit = max(paid - assessed, 0)
    overdue = sum(max(r.amount_rials - r.paid_rials, 0) for r in rows
                  if r.due_date < now_utc().date() and r.status != AssessmentStatus.paid)
    return {"assessed_rials": assessed, "paid_rials": paid,
            "debt_rials": debt, "credit_rials": credit, "overdue_rials": overdue}


def all_unit_balances(db: Session, market_id: int) -> list[dict]:
    out = []
    for u in db.query(Unit).filter(Unit.market_id == market_id).order_by(Unit.unit_number).all():
        b = unit_balance(db, market_id, u.id)
        row = _unit_label(db, u)
        row.update(b)
        row["status"] = "debtor" if b["debt_rials"] > 0 else ("creditor" if b["credit_rials"] > 0 else "settled")
        out.append(row)
    return out


def resident_summary(db: Session, market_id: int, user: User) -> dict:
    """خلاصهٔ شارژ ساکن: واحدهای من، قبض‌ها، پرداخت‌ها، بدهی/بستانکاری و روند ۱۲ دوره."""
    ms = db.query(Membership).filter(
        Membership.market_id == market_id, Membership.user_id == user.id,
        Membership.status == MembershipStatus.active).first()
    unit_ids = [ms.unit_id] if ms and ms.unit_id else []
    units = db.query(Unit).filter(Unit.id.in_(unit_ids)).all() if unit_ids else []
    per_unit = []
    for u in units:
        b = unit_balance(db, market_id, u.id)
        row = _unit_label(db, u)
        row.update(b)
        per_unit.append(row)
    assessments = db.query(ChargeAssessment).filter(
        ChargeAssessment.market_id == market_id,
        ChargeAssessment.unit_id.in_(unit_ids or [0])).order_by(
        ChargeAssessment.period_label.desc(), ChargeAssessment.id).limit(60).all()
    payments = db.query(ChargePayment).filter(
        ChargePayment.market_id == market_id,
        ChargePayment.unit_id.in_(unit_ids or [0])).order_by(ChargePayment.id.desc()).limit(30).all()
    # روند پرداخت من — به‌ازای هر دوره: مبلغ قبض و پرداخت‌شده
    trend_rows = db.query(
        ChargeAssessment.period_label,
        func.sum(ChargeAssessment.amount_rials),
        func.sum(ChargeAssessment.paid_rials),
    ).filter(
        ChargeAssessment.market_id == market_id,
        ChargeAssessment.unit_id.in_(unit_ids or [0]),
        ChargeAssessment.status != AssessmentStatus.void,
    ).group_by(ChargeAssessment.period_label).order_by(ChargeAssessment.period_label).all()
    trend = [{"period": t[0], "assessed_rials": int(t[1] or 0), "paid_rials": int(t[2] or 0)}
             for t in trend_rows][-12:]
    total_debt = sum(x["debt_rials"] for x in per_unit)
    total_credit = sum(x["credit_rials"] for x in per_unit)
    return {"units": per_unit, "total_debt_rials": total_debt, "total_credit_rials": total_credit,
            "assessments": [serialize_assessment(a) for a in assessments],
            "payments": [serialize_payment(p) for p in payments], "trend": trend}


def manager_report(db: Session, market_id: int) -> dict:
    """گزارش مدیر برج: روند وصول (قبض‌شده/دریافتی/نرخ)، معوق‌ترین واحدها، جمع‌ها."""
    trend_rows = db.query(
        ChargeAssessment.period_label,
        func.sum(ChargeAssessment.amount_rials),
        func.sum(ChargeAssessment.paid_rials),
        func.count(ChargeAssessment.id),
    ).filter(
        ChargeAssessment.market_id == market_id,
        ChargeAssessment.status != AssessmentStatus.void,
    ).group_by(ChargeAssessment.period_label).order_by(ChargeAssessment.period_label).all()
    trend = []
    for t in trend_rows[-12:]:
        assessed, paid = int(t[1] or 0), int(t[2] or 0)
        trend.append({"period": t[0], "assessed_rials": assessed, "collected_rials": paid,
                      "count": int(t[3]), "rate": round(paid / assessed * 100) if assessed else 0})
    balances = all_unit_balances(db, market_id)
    delinquents = sorted([b for b in balances if b["debt_rials"] > 0],
                         key=lambda b: -b["debt_rials"])[:10]
    total = unit_totals(db, market_id)
    return {"trend": trend, "delinquents": delinquents,
            "units": balances,
            "totals": total}


def unit_totals(db: Session, market_id: int) -> dict:
    rows = db.query(ChargeAssessment).filter(
        ChargeAssessment.market_id == market_id,
        ChargeAssessment.status != AssessmentStatus.void).all()
    assessed = sum(r.amount_rials for r in rows)
    paid = sum(r.paid_rials for r in rows)
    today = now_utc().date()
    overdue = sum(max(r.amount_rials - r.paid_rials, 0) for r in rows
                  if r.due_date < today and r.status != AssessmentStatus.paid)
    return {"assessed_rials": assessed, "collected_rials": paid,
            "remaining_rials": max(assessed - paid, 0), "overdue_rials": overdue,
            "collection_rate": round(paid / assessed * 100) if assessed else 0}


# ── serializerها ──

def serialize_assessment(a: ChargeAssessment) -> dict:
    return {"id": a.id, "unit_id": a.unit_id, "period_label": a.period_label,
            "amount_rials": a.amount_rials, "paid_rials": a.paid_rials,
            "remaining_rials": _remaining(a), "status": a.status,
            "due_date": a.due_date.isoformat(), "source": a.source,
            "area_m2": a.area_m2_snapshot, "tariff_title": a.tariff_title_snapshot,
            "note": a.note, "void_reason": a.void_reason,
            "created_at": a.created_at.isoformat()}


def serialize_payment(p: ChargePayment) -> dict:
    return {"id": p.id, "assessment_id": p.assessment_id, "unit_id": p.unit_id,
            "payer_user_id": p.payer_user_id, "amount_rials": p.amount_rials,
            "method": p.method, "ref": p.ref, "paid_at": p.paid_at.isoformat(),
            "note": p.note}


def serialize_tariff(t: ChargeTariff) -> dict:
    return {"id": t.id, "title": t.title, "mode": t.mode,
            "min_area_m2": t.min_area_m2, "max_area_m2": t.max_area_m2,
            "amount_rials": t.amount_rials, "is_active": t.is_active,
            "created_at": t.created_at.isoformat()}


def serialize_schedule(s: ChargeSchedule) -> dict:
    return {"id": s.id, "day_of_month": s.day_of_month, "due_days": s.due_days,
            "enabled": s.enabled, "last_period": s.last_period}
