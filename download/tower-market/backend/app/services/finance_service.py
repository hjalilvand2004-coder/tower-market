"""سرویس مالی برج — سرفصل‌های هزینه‌ای/درآمدی، ثبت سند و گزارش بستانکاری/بدهکاری.

قواعد:
- سرفصل‌ها فقط توسط مدیر برج یا حسابدار تعریف می‌شوند؛ هر سند هزینه/درآمد زیر یک سرفصل فعال ثبت می‌شود.
- ابطال سند فقط با دلیل و ممیزی؛ هیچ سندی حذف نمی‌شود (حسابداری سندمحور).
- دورهٔ هر سند از تاریخ وقوع به‌صورت جلالی محاسبه می‌شود (گزارش روند ماهانه).
- تراز صندوق = شارژهای وصول‌شده + سایر درآمدها − هزینه‌ها.
"""
from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, ValidationError
from app.core.jalali import period_label as jalali_period_label
from app.models import (AssessmentStatus, ChargeAssessment, EntryStatus, FinanceAccount,
                        FinanceEntry, FinanceKind, User)
from app.services import audit_service


def create_account(db: Session, market_id: int, actor: User, *, kind: str, name: str,
                   description: str | None = None) -> FinanceAccount:
    """تعریف سرفصل هزینه‌ای/درآمدی — نام در هر برج و هر نوع یکتاست."""
    if kind not in (FinanceKind.expense, FinanceKind.income):
        raise ValidationError("نوع سرفصل باید expense یا income باشد")
    name = name.strip()
    if len(name) < 2:
        raise ValidationError("نام سرفصل نامعتبر است")
    dup = db.query(FinanceAccount).filter(
        FinanceAccount.market_id == market_id, FinanceAccount.kind == kind,
        FinanceAccount.name == name).first()
    if dup is not None:
        raise Conflict("سرفصلی با این نام از قبل وجود دارد")
    a = FinanceAccount(market_id=market_id, kind=kind, name=name,
                       description=(description or None), created_by_id=actor.id)
    db.add(a)
    db.flush()
    audit_service.log_action(db, action="finance.account_create", market_id=market_id,
                             actor=actor, entity_type="finance_account", entity_id=a.id,
                             after={"kind": kind, "name": name})
    return a


def list_accounts(db: Session, market_id: int, *, active_only: bool = False) -> list[FinanceAccount]:
    q = db.query(FinanceAccount).filter(FinanceAccount.market_id == market_id)
    if active_only:
        q = q.filter(FinanceAccount.is_active == True)  # noqa: E712
    return q.order_by(FinanceAccount.kind, FinanceAccount.name).all()


def set_account_status(db: Session, market_id: int, actor: User, *, account_id: int,
                       is_active: bool, reason: str) -> FinanceAccount:
    a = db.get(FinanceAccount, account_id)
    if a is None or a.market_id != market_id:
        raise NotFound("سرفصل یافت نشد")
    a.is_active = is_active
    audit_service.log_action(db, action=f"finance.account_{'enable' if is_active else 'disable'}",
                             market_id=market_id, actor=actor,
                             entity_type="finance_account", entity_id=a.id,
                             after={"is_active": is_active, "reason": reason})
    db.flush()
    return a


def create_entry(db: Session, market_id: int, actor: User, *, account_id: int, amount_rials: int,
                 title: str, occurred_at: date, method: str = "cash",
                 receipt_no: str | None = None) -> FinanceEntry:
    """ثبت سند هزینه/درآمد — سرفصل فعال، مبلغ مثبت، دورهٔ جلالی از تاریخ وقوع."""
    acc = db.get(FinanceAccount, account_id)
    if acc is None or acc.market_id != market_id:
        raise NotFound("سرفصل یافت نشد")
    if not acc.is_active:
        raise Conflict("سرفصل غیرفعال است — ابتدا آن را فعال کنید")
    if amount_rials <= 0:
        raise ValidationError("مبلغ سند باید مثبت باشد")
    if len(title.strip()) < 3:
        raise ValidationError("شرح سند الزامی است")
    e = FinanceEntry(
        market_id=market_id, account_id=account_id, direction=acc.kind,
        amount_rials=amount_rials, title=title.strip(), occurred_at=occurred_at,
        method=method, receipt_no=receipt_no,
        period_label=jalali_period_label(occurred_at), created_by_id=actor.id)
    db.add(e)
    db.flush()
    audit_service.log_action(db, action=f"finance.entry_{acc.kind}", market_id=market_id,
                             actor=actor, entity_type="finance_entry", entity_id=e.id,
                             after={"account": acc.name, "amount_rials": amount_rials,
                                    "title": title.strip(), "occurred_at": occurred_at.isoformat(),
                                    "method": method})
    return e


def void_entry(db: Session, market_id: int, actor: User, *, entry_id: int,
               reason: str) -> FinanceEntry:
    e = db.get(FinanceEntry, entry_id)
    if e is None or e.market_id != market_id:
        raise NotFound("سند یافت نشد")
    if e.status == EntryStatus.void:
        raise Conflict("این سند قبلاً ابطال شده است")
    if len(reason.strip()) < 10:
        raise ValidationError("ثبت دلیل ابطال سند الزامی است")
    e.status = EntryStatus.void
    e.void_reason = reason.strip()[:300]
    audit_service.log_action(db, action="finance.entry_void", market_id=market_id,
                             actor=actor, entity_type="finance_entry", entity_id=e.id,
                             after={"reason": e.void_reason})
    db.flush()
    return e


def list_entries(db: Session, market_id: int, *, kind: str | None = None,
                 account_id: int | None = None, page: int = 1,
                 page_size: int = 30) -> list[FinanceEntry]:
    q = db.query(FinanceEntry).filter(FinanceEntry.market_id == market_id)
    if kind:
        q = q.filter(FinanceEntry.direction == kind)
    if account_id:
        q = q.filter(FinanceEntry.account_id == account_id)
    return q.order_by(FinanceEntry.occurred_at.desc(), FinanceEntry.id.desc()).offset(
        (page - 1) * page_size).limit(min(page_size, 100)).all()


def finance_report(db: Session, market_id: int) -> dict:
    """گزارش مالی برج: درآمد/هزینه کل و به‌تفکیک سرفصل، روند ۱۲ دورهٔ جلالی، تراز صندوق."""
    rows = db.query(
        FinanceEntry.direction,
        FinanceEntry.period_label,
        func.sum(FinanceEntry.amount_rials),
    ).filter(
        FinanceEntry.market_id == market_id, FinanceEntry.status == EntryStatus.active,
    ).group_by(FinanceEntry.direction, FinanceEntry.period_label).all()

    by_period: dict[str, dict] = {}
    for direction, period, total in rows:
        p = by_period.setdefault(period, {"income_rials": 0, "expense_rials": 0})
        if direction == FinanceKind.income:
            p["income_rials"] += int(total or 0)
        else:
            p["expense_rials"] += int(total or 0)
    trend = [{"period": k, **v} for k, v in sorted(by_period.items())][-12:]

    by_account = db.query(
        FinanceAccount.name, FinanceEntry.direction,
        func.sum(FinanceEntry.amount_rials),
    ).join(FinanceAccount, FinanceEntry.account_id == FinanceAccount.id).filter(
        FinanceEntry.market_id == market_id, FinanceEntry.status == EntryStatus.active,
    ).group_by(FinanceAccount.name, FinanceEntry.direction).all()
    accounts = [{"account": n, "kind": d, "total_rials": int(t or 0)} for n, d, t in by_account]
    accounts.sort(key=lambda x: -x["total_rials"])

    income = sum(t[2] for t in rows if t[0] == FinanceKind.income) or 0
    expense = sum(t[2] for t in rows if t[0] == FinanceKind.expense) or 0
    # شارژهای وصول‌شده = درآمد اصلی برج
    charge_paid = db.query(func.sum(ChargeAssessment.paid_rials)).filter(
        ChargeAssessment.market_id == market_id,
        ChargeAssessment.status != AssessmentStatus.void).scalar() or 0
    fund_balance = charge_paid + income - expense
    return {
        "income_rials": income, "expense_rials": expense,
        "charge_collected_rials": charge_paid,
        "fund_balance_rials": fund_balance,
        "by_account": accounts, "trend": trend,
    }


def serialize_account(a: FinanceAccount) -> dict:
    return {"id": a.id, "kind": a.kind, "name": a.name, "description": a.description,
            "is_active": a.is_active, "created_at": a.created_at.isoformat()}


def serialize_entry(e: FinanceEntry, account_name: str | None = None) -> dict:
    return {"id": e.id, "account_id": e.account_id, "account_name": account_name,
            "direction": e.direction, "amount_rials": e.amount_rials, "title": e.title,
            "occurred_at": e.occurred_at.isoformat(), "method": e.method,
            "receipt_no": e.receipt_no, "period_label": e.period_label,
            "status": e.status, "void_reason": e.void_reason,
            "created_at": e.created_at.isoformat()}
