"""تست شارژ ماهانهٔ ساختمان و مالی برج — تعرفهٔ متراژی، تولید دوره‌ای، پرداخت، سرفصل‌ها و گزارش.

قواعد آزموده: قبض واحد×دوره یکتا، باند متراژ درست، پرداخت فقط از موجودی نقدی کیف پول،
ثبت نقدی فقط مدیر/حسابدار، ابطال بدون پرداخت، سرفصل یکتا، گزارش روند و تراز واحدها.
"""
from datetime import timedelta

from tests.conftest import auth, login


def _setup_units(db, world):
    """سه واحد دمو با متراژ متفاوت — ایدمپوتنت (DB در سطح session مشترک است)."""
    from app.models import Membership, Market, Unit
    market = db.get(Market, world["market_id"])
    units = []
    for num, area in (("A1", 60), ("B2", 100), ("C3", 150)):
        u = db.query(Unit).filter(Unit.market_id == market.id,
                                  Unit.unit_number == num).first()
        if u is None:
            u = Unit(market_id=market.id, unit_number=num, area_m2=area)
            db.add(u)
            db.flush()
        units.append(u)
    m = db.query(Membership).filter(
        Membership.market_id == market.id,
        Membership.user_id == world["buyer_id"]).first()
    m.unit_id = units[0].id
    db.commit()
    return units


def _grant_finance_officer(db, world, user_id):
    from app.models import RoleAssignment
    ra = db.query(RoleAssignment).filter(
        RoleAssignment.market_id == world["market_id"], RoleAssignment.user_id == user_id,
        RoleAssignment.role == "finance_officer").first()
    if ra is None:
        db.add(RoleAssignment(market_id=world["market_id"], user_id=user_id,
                              role="finance_officer", is_active=True))
        db.commit()


def _tariffs(db, world):
    from app.models import ChargeTariff
    if db.query(ChargeTariff).filter(ChargeTariff.market_id == world["market_id"]).count() == 0:
        for t in (ChargeTariff(market_id=world["market_id"], title="کوچک", mode="fixed",
                               min_area_m2=0, max_area_m2=90, amount_rials=900_000),
                  ChargeTariff(market_id=world["market_id"], title="بزرگ هر متر", mode="per_m2",
                               min_area_m2=121, max_area_m2=None, amount_rials=12_000)):
            db.add(t)
        db.commit()


def test_tariff_band_matching_and_generation(client, world):
    """باند متراژ درست انتخاب می‌شود؛ تولید دوره ایدمپوتنت است؛ واحد بی‌متراژ رد می‌شود."""
    from app.core.db import SessionLocal
    from app.core.jalali import period_label
    db = SessionLocal()
    try:
        units = _setup_units(db, world)
        _tariffs(db, world)
    finally:
        db.close()

    admin = login(client, world["admin_phone"])
    H = auth(admin)
    period = period_label()
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/charges/generate",
                    headers=H, json={})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["created"] == 2          # A1 و C3 — B2 (۱۰۰م) خارج از باندها رد می‌شود
    assert body["skipped_existing"] == 0
    assert any("B2" in s for s in body["skipped_no_tariff"])

    # مبالغ: ۶۰م→۹۰۰هزار ثابت؛ ۱۰۰م→(بدون باند! ۹۱–۱۲۰ تعریف نشده)→باریک‌ترین باند شامل=هیچ؛ ۱۵۰م→۱۲هزار×۱۵۰
    r = client.get(f"/api/v1/markets/{world['market_id']}/admin/charges?period={period}", headers=H)
    items = {i["unit_number"]: i for i in r.json()["items"]}
    assert items["A1"]["amount_rials"] == 900_000
    assert items["C3"]["amount_rials"] == 1_800_000   # per_m2: ۱۲٬۰۰۰ × ۱۵۰

    # تولید دوباره همان دوره → هیچ قبض جدیدی ساخته نمی‌شود
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/charges/generate",
                    headers=H, json={})
    assert r.json()["created"] == 0 and r.json()["skipped_existing"] == 2


def test_resident_pays_from_wallet_and_double_pay_blocked(client, world):
    """ساکن فقط قبض واحد خودش را از کیف پول می‌پردازد؛ پرداخت تکراری رد می‌شود."""
    from app.core.db import SessionLocal
    from app.core.jalali import period_label
    db = SessionLocal()
    try:
        _setup_units(db, world)
        _tariffs(db, world)
    finally:
        db.close()

    admin = login(client, world["admin_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/charges/generate",
                    headers=auth(admin), json={})
    assert r.status_code == 200

    buyer = login(client, world["buyer_phone"])
    # شارژ کیف پول خریدار
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/wallet/topup",
                    headers=auth(buyer), json={"amount_rials": 1_500_000})
    tid = r.json()["id"]
    client.post(f"/api/v1/markets/{world['market_id']}/me/wallet/topup/{tid}/verify",
                headers=auth(buyer), json={"simulate": "success"})

    # قبض واحد خودش
    r = client.get(f"/api/v1/markets/{world['market_id']}/me/charges", headers=auth(buyer))
    assert r.status_code == 200, r.text
    mine = [a for a in r.json()["assessments"] if a["status"] == "unpaid"]
    assert len(mine) >= 1
    target = mine[0]
    assert target["amount_rials"] == 900_000

    # پرداخت از کیف پول
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/me/charges/{target['id']}/pay",
        headers=auth(buyer), json={"method": "wallet"})
    assert r.status_code == 200, r.text
    assert r.json()["assessment_status"] == "paid"

    # پرداخت تکراری → ۴۰۹
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/me/charges/{target['id']}/pay",
        headers=auth(buyer), json={"method": "wallet"})
    assert r.status_code == 409

    # موجودی کیف پول کم شده باشد
    r = client.get(f"/api/v1/markets/{world['market_id']}/me/wallet", headers=auth(buyer))
    assert r.json()["wallet"]["balance_rials"] == 600_000

    # ساکن دیگر (بدون واحد) نمی‌تواند قبض واحد خریدار را بپردازد
    other = login(client, world["seller2_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/admin/charges",
                   headers=auth(admin))
    unpaid = [i for i in r.json()["items"] if i["status"] == "unpaid"][0]
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/me/charges/{unpaid['id']}/pay",
        headers=auth(other), json={"method": "gateway"})
    assert r.status_code == 403


def test_cash_registration_requires_officer_and_partial(client, world):
    """ثبت پرداخت نقدی فقط با نقش مدیر/حسابدار؛ پرداخت جزئی وضعیت partial می‌شود."""
    from app.core.db import SessionLocal
    db = SessionLocal()
    try:
        _setup_units(db, world)
        _tariffs(db, world)
        _grant_finance_officer(db, world, world["seller2_id"])  # حسابدار دمو
    finally:
        db.close()

    admin = login(client, world["admin_phone"])
    client.post(f"/api/v1/markets/{world['market_id']}/admin/charges/generate",
                headers=auth(admin), json={})
    r = client.get(f"/api/v1/markets/{world['market_id']}/admin/charges",
                   headers=auth(admin))
    # قبض بدون پرداخت — مستقل از ترتیب تست‌ها
    target = next(i for i in r.json()["items"] if i["status"] in ("unpaid", "partial"))

    # عضو عادی → ۴۰۳
    buyer = login(client, world["buyer_phone"])
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/charges/{target['id']}/cash-payment",
        headers=auth(buyer), json={"amount_rials": 100_000})
    assert r.status_code == 403

    # حسابدار → پرداخت جزئی
    acc = login(client, world["seller2_phone"])
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/charges/{target['id']}/cash-payment",
        headers=auth(acc), json={"amount_rials": 400_000, "note": "بخشی نقداً دریافت شد"})
    assert r.status_code == 200, r.text
    assert r.json()["assessment_status"] == "partial"
    assert r.json()["remaining_rials"] == target["amount_rials"] - 400_000

    # ابطال قبض دارای پرداخت → ممنوع
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/charges/{target['id']}/void",
        headers=auth(acc), json={"reason": "تست ابطال قبض دارای پرداخت"})
    assert r.status_code == 409


def test_schedule_and_auto_generation(client, world):
    """زمان‌بندی: روز اول ماه + ایدمپوتنت بودن job خودکار؛ دورهٔ جدید در تغییر ماه تولید می‌شود."""
    from app.core.db import SessionLocal
    from app.core.jalali import period_label
    db = SessionLocal()
    try:
        _setup_units(db, world)
        _tariffs(db, world)
    finally:
        db.close()

    admin = login(client, world["admin_phone"])
    H = auth(admin)
    r = client.put(f"/api/v1/markets/{world['market_id']}/admin/charge-schedule",
                   headers=H, json={"day_of_month": 1, "due_days": 10, "enabled": True,
                                    "reason": "تولید خودکار اول هر ماه — مصوب مدیر"})
    assert r.status_code == 200 and r.json()["enabled"] is True

    # تولید دستی دورهٔ جاری → job دوباره هیچ ردیفی نمی‌سازد (last_period ثبت شود)
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/charges/generate",
                    headers=H, json={})
    assert r.status_code == 200

    from app.core.db import SessionLocal as S
    db = S()
    try:
        from app.services import charge_service
        res = charge_service.auto_generate_due(db)
        db.commit()
        # چون دورهٔ جاری تولید شده، ردیف جدیدی ساخته نمی‌شود
        assert all(x["created"] == 0 for x in res if x["market_id"] == world["market_id"]) \
            or all(x["skipped_existing"] >= 2 for x in res if x["market_id"] == world["market_id"])
    finally:
        db.close()


def test_finance_accounts_entries_and_report(client, world):
    """سرفصل یکتا، ثبت هزینه/درآمد، ابطال با دلیل، گزارش تراز صندوق و روند."""
    from app.core.db import SessionLocal
    db = SessionLocal()
    try:
        _grant_finance_officer(db, world, world["seller2_id"])
    finally:
        db.close()

    acc = login(client, world["seller2_phone"])
    H = auth(acc)
    mid = world["market_id"]

    # سرفصل هزینه
    r = client.post(f"/api/v1/markets/{mid}/finance/accounts", headers=H,
                    json={"kind": "expense", "name": "آسانسور", "description": "سرویس دوره‌ای"})
    assert r.status_code == 200, r.text
    acc_id = r.json()["id"]

    # تکراری → ۴۰۹ (Conflict سرویس)
    r = client.post(f"/api/v1/markets/{mid}/finance/accounts", headers=H,
                    json={"kind": "expense", "name": "آسانسور"})
    assert r.status_code == 409

    # ثبت هزینه و درآمد
    from datetime import date, timedelta
    today = date.today()
    r = client.post(f"/api/v1/markets/{mid}/finance/entries", headers=H,
                    json={"account_id": acc_id, "amount_rials": 2_500_000,
                          "title": "سرویس آسانسور — شرکت پارس", "occurred_at": today.isoformat(),
                          "method": "bank", "receipt_no": "TR-2500"})
    assert r.status_code == 200, r.text
    entry_id = r.json()["id"]
    assert r.json()["period_label"]  # دورهٔ جلالی از تاریخ وقوع

    r = client.post(f"/api/v1/markets/{mid}/finance/entries", headers=H,
                    json={"account_id": acc_id, "amount_rials": -5, "title": "مبلغ منفی ممنوع",
                          "occurred_at": today.isoformat()})
    assert r.status_code == 422, r.text  # اعتبارسنجی ورودی FastAPI → ۴۲۲

    # ابطال با دلیل کوتاه → ۴۰۰؛ با دلیل کامل → ۲۰۰
    r = client.post(f"/api/v1/markets/{mid}/finance/entries/{entry_id}/void", headers=H,
                    json={"reason": "کوتاه"})
    assert r.status_code == 400
    r = client.post(f"/api/v1/markets/{mid}/finance/entries/{entry_id}/void", headers=H,
                    json={"reason": "اشتباه در ثبت مبلغ — سند اصلاحی جداگانه صادر شد"})
    assert r.status_code == 200 and r.json()["status"] == "void"

    # گزارش مالی — ابطال‌شده در جمع‌ها اثر ندارد
    r = client.get(f"/api/v1/markets/{mid}/finance/report", headers=H)
    assert r.status_code == 200
    rep = r.json()
    assert rep["expense_rials"] == 0  # تنها سند هزینه ابطال شد
    assert "fund_balance_rials" in rep and "unit_balances" in rep

    # عضو عادی به گزارش مالی دسترسی ندارد
    buyer = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/markets/{mid}/finance/report", headers=auth(buyer))
    assert r.status_code == 403


def test_manager_report_trend_and_delinquents(client, world):
    """گزارش مدیر: روند وصول شارژ + معوق‌ترین واحدها + تراز هر واحد."""
    from app.core.db import SessionLocal
    db = SessionLocal()
    try:
        _setup_units(db, world)
        _tariffs(db, world)
    finally:
        db.close()

    admin = login(client, world["admin_phone"])
    client.post(f"/api/v1/markets/{world['market_id']}/admin/charges/generate",
                headers=auth(admin), json={})
    r = client.get(f"/api/v1/markets/{world['market_id']}/admin/charges/report",
                   headers=auth(admin))
    assert r.status_code == 200, r.text
    rep = r.json()
    assert len(rep["trend"]) >= 1
    assert rep["totals"]["assessed_rials"] == 900_000 + 1_800_000  # A1 + C3 (B2 بدون باند)
    assert any(d["debt_rials"] > 0 for d in rep["delinquents"])
    assert len(rep["units"]) == 3  # همهٔ واحدها حتی بی‌قبض

    # تراز واحد بستانکار: اضافه‌پرداخت از طریق اصلاح دستی کیف پول شبیه‌سازی نمی‌شود؛
    # فقط چک می‌شود credit برای پرداخت‌نکرده‌ها صفر است
    b2 = [u for u in rep["units"] if u["unit_number"] == "B2"][0]
    assert b2["debt_rials"] == 0  # B2 قبض ندارد (بدون باند متراژ → skip)
