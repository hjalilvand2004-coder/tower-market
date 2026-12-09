"""API شارژ ماهانهٔ ساختمان و مالی برج — نسخهٔ ۱٫۱۱.

- ساکن: مشاهدهٔ شارژهای واحد خود + پرداخت (کیف پول/درگاه).
- مدیر برج / حسابدار (finance_officer): تعرفه‌ها، زمان‌بندی تولید خودکار، صدور دستی،
  ثبت پرداخت نقدی، گزارش روند وصول، سرفصل‌ها، ثبت هزینه/درآمد، تراز واحدها.
"""
from datetime import date

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, require_active_member, require_finance_officer
from app.core.errors import NotFound, PermissionDenied
from app.core.jalali import period_label as jalali_period_label
from app.core.jalali import period_label_fa
from app.models import (AssessmentStatus, ChargeAssessment, ChargeMethod, ChargeSchedule,
                        ChargeTariff, Membership, MembershipStatus, TariffMode, Unit, User)
from app.services import charge_service, finance_service

router = APIRouter(tags=["charges"])


# ── ساکن ──

@router.get("/markets/{market_id}/me/charges")
def my_charges(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None):
    """شارژ ماهانهٔ من — قبض‌ها، پرداخت‌ها، بدهی/بستانکاری و روند پرداخت."""
    require_active_member(market_id=market_id, db=db, user=user)
    res = charge_service.resident_summary(db, market_id, user)
    res["period_label_fa"] = period_label_fa(jalali_period_label())
    return res


class PayChargeIn(BaseModel):
    method: str = Field(pattern="^(wallet|gateway)$")
    simulate: str | None = None


@router.post("/markets/{market_id}/me/charges/{assessment_id}/pay")
def pay_charge(market_id: int, assessment_id: int, payload: PayChargeIn, request: Request,
               db: Session = Depends(get_db), user: CurrentUser = None):
    """پرداخت شارژ ماهانه — کل مبلغ باقیمانده از کیف پول یا درگاه (آزمایشی)."""
    require_active_member(market_id=market_id, db=db, user=user)
    a = db.get(ChargeAssessment, assessment_id)
    if a is None or a.market_id != market_id:
        raise NotFound("قبض شارژ یافت نشد")
    ip = request.client.host if request.client else None
    res = charge_service.pay_charge(db, a, user, method=payload.method,
                                    simulate=payload.simulate, ip=ip)
    db.commit()
    return res


# ── مدیر برج / حسابدار ──

class TariffIn(BaseModel):
    title: str
    mode: str = Field(pattern="^(fixed|per_m2)$")
    min_area_m2: int = Field(ge=0)
    max_area_m2: int | None = Field(default=None, ge=0)
    amount_rials: int = Field(gt=0)


@router.get("/markets/{market_id}/admin/charge-tariffs")
def list_tariffs(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                 _o: None = Depends(require_finance_officer)):
    ts = db.query(ChargeTariff).filter(ChargeTariff.market_id == market_id).order_by(
        ChargeTariff.min_area_m2).all()
    return {"items": [charge_service.serialize_tariff(t) for t in ts]}


@router.post("/markets/{market_id}/admin/charge-tariffs")
def create_tariff(market_id: int, payload: TariffIn, db: Session = Depends(get_db),
                  user: CurrentUser = None, _o: None = Depends(require_finance_officer)):
    """تعریف تعرفهٔ شارژ به تفکیک باند متراژ — مبلغ ثابت ماهانه یا هر متر مربع."""
    if payload.max_area_m2 is not None and payload.max_area_m2 < payload.min_area_m2:
        raise PermissionDenied("سقف متراژ باید از کف متراژ بزرگ‌تر یا مساوی آن باشد")
    t = ChargeTariff(market_id=market_id, title=payload.title.strip(), mode=payload.mode,
                     min_area_m2=payload.min_area_m2, max_area_m2=payload.max_area_m2,
                     amount_rials=payload.amount_rials, created_by_id=user.id)
    db.add(t)
    db.flush()
    from app.services import audit_service
    audit_service.log_action(db, action="charge.tariff_create", market_id=market_id, actor=user,
                             entity_type="charge_tariff", entity_id=t.id,
                             after=payload.model_dump())
    db.commit()
    return charge_service.serialize_tariff(t)


class TariffStatusIn(BaseModel):
    is_active: bool
    reason: str


@router.post("/markets/{market_id}/admin/charge-tariffs/{tariff_id}/status")
def tariff_status(market_id: int, tariff_id: int, payload: TariffStatusIn,
                  db: Session = Depends(get_db), user: CurrentUser = None,
                  _o: None = Depends(require_finance_officer)):
    t = db.get(ChargeTariff, tariff_id)
    if t is None or t.market_id != market_id:
        raise NotFound("تعرفه یافت نشد")
    t.is_active = payload.is_active
    from app.services import audit_service
    audit_service.log_action(db, action="charge.tariff_status", market_id=market_id, actor=user,
                             entity_type="charge_tariff", entity_id=t.id,
                             after={"is_active": payload.is_active, "reason": payload.reason})
    db.commit()
    return charge_service.serialize_tariff(t)


@router.get("/markets/{market_id}/admin/charge-schedule")
def get_schedule(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                 _o: None = Depends(require_finance_officer)):
    s = charge_service.get_or_create_schedule(db, market_id)
    return charge_service.serialize_schedule(s)


class ScheduleIn(BaseModel):
    day_of_month: int = Field(ge=1, le=31)
    due_days: int = Field(ge=1, le=31)
    enabled: bool
    reason: str


@router.put("/markets/{market_id}/admin/charge-schedule")
def put_schedule(market_id: int, payload: ScheduleIn, db: Session = Depends(get_db),
                 user: CurrentUser = None, _o: None = Depends(require_finance_officer)):
    """تنظیم تولید خودکار شارژ — مثلاً روز اول هر ماه با مهلت ۱۰ روز."""
    s = charge_service.get_or_create_schedule(db, market_id)
    before = charge_service.serialize_schedule(s)
    s.day_of_month = payload.day_of_month
    s.due_days = payload.due_days
    s.enabled = payload.enabled
    s.updated_by_id = user.id
    from app.services import audit_service
    audit_service.log_action(db, action="charge.schedule_update", market_id=market_id,
                             actor=user, entity_type="charge_schedule", entity_id=s.id,
                             before=before, after=payload.model_dump())
    db.commit()
    return charge_service.serialize_schedule(s)


class GenerateIn(BaseModel):
    period_label: str | None = None  # خالی = دورهٔ جاری
    due_days: int | None = Field(default=None, ge=1, le=31)


@router.post("/markets/{market_id}/admin/charges/generate")
def generate(market_id: int, payload: GenerateIn, db: Session = Depends(get_db),
             user: CurrentUser = None, _o: None = Depends(require_finance_officer)):
    """صدور قبض‌های شارژ برای یک دوره (پیش‌فرض: دورهٔ جاری) — ایدمپوتنت."""
    period = payload.period_label or jalali_period_label()
    s = charge_service.get_or_create_schedule(db, market_id)
    res = charge_service.generate_period(
        db, market_id, period, actor=user,
        due_days=payload.due_days or s.due_days)
    db.commit()
    res["period_label_fa"] = period_label_fa(period)
    return res


@router.get("/markets/{market_id}/admin/charges")
def list_assessments(market_id: int, period: str | None = None, status: str | None = None,
                     db: Session = Depends(get_db), user: CurrentUser = None,
                     _o: None = Depends(require_finance_officer)):
    """قبض‌های شارژ به تفکیک دوره — با اطلاعات واحد و ساکن."""
    q = db.query(ChargeAssessment).filter(ChargeAssessment.market_id == market_id)
    if period:
        q = q.filter(ChargeAssessment.period_label == period)
    if status:
        q = q.filter(ChargeAssessment.status == status)
    items = q.order_by(ChargeAssessment.period_label.desc(),
                       ChargeAssessment.unit_id).limit(300).all()
    out = []
    for a in items:
        d = charge_service.serialize_assessment(a)
        u = db.get(Unit, a.unit_id)
        d["unit_number"] = u.unit_number if u else None
        m = db.query(Membership).filter(
            Membership.market_id == market_id, Membership.unit_id == a.unit_id,
            Membership.status == MembershipStatus.active).first()
        d["resident_name"] = (m.full_name if m and m.full_name else None)
        out.append(d)
    periods = [r[0] for r in db.query(ChargeAssessment.period_label).filter(
        ChargeAssessment.market_id == market_id).distinct().order_by(
        ChargeAssessment.period_label.desc()).all()]
    return {"items": out, "periods": periods, "current_period": jalali_period_label(),
            "current_period_fa": period_label_fa(jalali_period_label())}


class CashPayIn(BaseModel):
    amount_rials: int = Field(gt=0)
    note: str | None = None


@router.post("/markets/{market_id}/admin/charges/{assessment_id}/cash-payment")
def cash_payment(market_id: int, assessment_id: int, payload: CashPayIn, request: Request,
                 db: Session = Depends(get_db), user: CurrentUser = None,
                 _o: None = Depends(require_finance_officer)):
    """ثبت پرداخت نقدی/کارتی شارژ ساکن توسط مدیر یا حسابدار."""
    a = db.get(ChargeAssessment, assessment_id)
    if a is None or a.market_id != market_id:
        raise NotFound("قبض شارژ یافت نشد")
    ip = request.client.host if request.client else None
    res = charge_service.register_cash_payment(db, user, a, amount_rials=payload.amount_rials,
                                               note=payload.note, ip=ip)
    db.commit()
    return res


class VoidIn(BaseModel):
    reason: str


@router.post("/markets/{market_id}/admin/charges/{assessment_id}/void")
def void_assessment(market_id: int, assessment_id: int, payload: VoidIn, request: Request,
                    db: Session = Depends(get_db), user: CurrentUser = None,
                    _o: None = Depends(require_finance_officer)):
    a = db.get(ChargeAssessment, assessment_id)
    if a is None or a.market_id != market_id:
        raise NotFound("قبض شارژ یافت نشد")
    ip = request.client.host if request.client else None
    res = charge_service.void_assessment(db, user, a, reason=payload.reason, ip=ip)
    db.commit()
    return res


@router.get("/markets/{market_id}/admin/charges/report")
def charges_report(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                   _o: None = Depends(require_finance_officer)):
    """گزارش روند وصول شارژ، معوق‌ترین واحدها و تراز همهٔ واحدها."""
    res = charge_service.manager_report(db, market_id)
    res["current_period"] = jalali_period_label()
    res["current_period_fa"] = period_label_fa(jalali_period_label())
    return res


# ── سرفصل‌ها و اسناد مالی ──

class AccountIn(BaseModel):
    kind: str = Field(pattern="^(expense|income)$")
    name: str
    description: str | None = None


@router.get("/markets/{market_id}/finance/accounts")
def finance_accounts(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                     _o: None = Depends(require_finance_officer)):
    return {"items": [finance_service.serialize_account(a)
                      for a in finance_service.list_accounts(db, market_id)]}


@router.post("/markets/{market_id}/finance/accounts")
def finance_account_create(market_id: int, payload: AccountIn, db: Session = Depends(get_db),
                           user: CurrentUser = None, _o: None = Depends(require_finance_officer)):
    """تعریف سرفصل هزینه‌ای/درآمدی برج."""
    a = finance_service.create_account(db, market_id, user, kind=payload.kind,
                                       name=payload.name, description=payload.description)
    db.commit()
    return finance_service.serialize_account(a)


class AccountStatusIn(BaseModel):
    is_active: bool
    reason: str


@router.post("/markets/{market_id}/finance/accounts/{account_id}/status")
def finance_account_status(market_id: int, account_id: int, payload: AccountStatusIn,
                           db: Session = Depends(get_db), user: CurrentUser = None,
                           _o: None = Depends(require_finance_officer)):
    a = finance_service.set_account_status(db, market_id, user, account_id=account_id,
                                           is_active=payload.is_active, reason=payload.reason)
    db.commit()
    return finance_service.serialize_account(a)


class EntryIn(BaseModel):
    account_id: int
    amount_rials: int = Field(gt=0)
    title: str
    occurred_at: date
    method: str = Field(default="cash", pattern="^(cash|bank|other)$")
    receipt_no: str | None = None


@router.get("/markets/{market_id}/finance/entries")
def finance_entries(market_id: int, kind: str | None = None, account_id: int | None = None,
                    page: int = 1, db: Session = Depends(get_db), user: CurrentUser = None,
                    _o: None = Depends(require_finance_officer)):
    es = finance_service.list_entries(db, market_id, kind=kind, account_id=account_id, page=page)
    accs = {a.id: a.name for a in finance_service.list_accounts(db, market_id)}
    return {"items": [finance_service.serialize_entry(e, accs.get(e.account_id)) for e in es]}


@router.post("/markets/{market_id}/finance/entries")
def finance_entry_create(market_id: int, payload: EntryIn, db: Session = Depends(get_db),
                         user: CurrentUser = None, _o: None = Depends(require_finance_officer)):
    """ثبت سند هزینه/درآمد برج زیر یک سرفصل — با تاریخ وقوع و شمارهٔ سند."""
    e = finance_service.create_entry(db, market_id, user, account_id=payload.account_id,
                                     amount_rials=payload.amount_rials, title=payload.title,
                                     occurred_at=payload.occurred_at, method=payload.method,
                                     receipt_no=payload.receipt_no)
    db.commit()
    return finance_service.serialize_entry(e, None)


class EntryVoidIn(BaseModel):
    reason: str


@router.post("/markets/{market_id}/finance/entries/{entry_id}/void")
def finance_entry_void(market_id: int, entry_id: int, payload: EntryVoidIn,
                       db: Session = Depends(get_db), user: CurrentUser = None,
                       _o: None = Depends(require_finance_officer)):
    e = finance_service.void_entry(db, market_id, user, entry_id=entry_id, reason=payload.reason)
    db.commit()
    return finance_service.serialize_entry(e)


@router.get("/markets/{market_id}/finance/report")
def finance_report(market_id: int, db: Session = Depends(get_db), user: CurrentUser = None,
                   _o: None = Depends(require_finance_officer)):
    """گزارش مالی برج: درآمد/هزینه، تفکیک سرفصل، روند ماهانه، تراز صندوق."""
    res = finance_service.finance_report(db, market_id)
    res["unit_balances"] = charge_service.all_unit_balances(db, market_id)
    res["current_period_fa"] = period_label_fa(jalali_period_label())
    return res
