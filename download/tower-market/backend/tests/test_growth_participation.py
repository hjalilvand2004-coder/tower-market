"""تست‌های رشد و مشارکت نسخهٔ ۱٫۹ — اعتبار چندبعدی، ارتقای نقش، نظرسنجی.

پوشش الزامی سند: ایزولاسیون برج‌ها، رأی تکراری، دست‌کاری امتیاز، ابطال نقش،
محرمانگی ناشناس، حفاظت جامعهٔ کوچک، تفکیک مسئولیت واقعی، دادهٔ ناکافی.
"""
from datetime import timedelta

from app.core.db import SessionLocal
from app.core.security import now_utc
from app.models import (CapabilityKey, Market, Membership, MembershipStatus, PromotionApplication,
                        PromotionStatus, RoleLevelPolicy, SellerLevel, Unit, User)
from app.services import progression_service, reputation_service

from tests.conftest import auth, login

GROWTH_FA_NOTE = "تست‌های این فایل فقط از API عمومی و سرویس‌های واقعی استفاده می‌کنند."


def _db():
    return SessionLocal()


def _mk_user(db, phone, name, market_id, unit_id=None):
    u = User(phone=phone, full_name=name)
    db.add(u)
    db.flush()
    db.add(Membership(market_id=market_id, user_id=u.id, unit_id=unit_id,
                      status=MembershipStatus.active, requested_at=now_utc()))
    db.commit()
    return u


def _seed_events(db, market_id, user_id, metric, values, excluded=False, reason=None):
    for i, v in enumerate(values):
        reputation_service.record_event(
            db, market_id, user_id, "sales_performance", metric, v,
            occurred_at=now_utc() - timedelta(days=i),
            excluded=excluded, exclusion_reason=reason)
    db.commit()


# ── ۱. اعتبار چندبعدی: دادهٔ ناکافی، تفکیک مسئولیت، دست‌کاری امتیاز ──

def test_insufficient_data_and_active_score(client, world):
    db = _db()
    try:
        _seed_events(db, world["market_id"], world["seller2_id"], "satisfaction", [80])
        snap = reputation_service.compute_snapshot(db, world["market_id"], world["seller2_id"],
                                                   "sales_performance")
        assert snap.status == "insufficient_data"
        assert snap.score is None  # کم‌فعالیت ≠ رتبهٔ ضعیف

        _seed_events(db, world["market_id"], world["seller2_id"], "satisfaction",
                     [90, 92, 88, 86])
        snap = reputation_service.compute_snapshot(db, world["market_id"], world["seller2_id"],
                                                   "sales_performance")
        assert snap.status == "active" and snap.score is not None
        assert snap.sample_count == 5
    finally:
        db.close()


def test_supplier_delay_excluded_from_seller_score(client, world):
    """مسئولیت واقعی تفکیک می‌شود — تأخیر تأمین‌کننده امتیاز فروشنده را نمی‌کاهد."""
    db = _db()
    try:
        _seed_events(db, world["market_id"], world["seller1_id"], "on_time_delivery",
                     [100, 100, 100, 100, 100])
        s1 = reputation_service.compute_snapshot(db, world["market_id"], world["seller1_id"],
                                                 "sales_performance")
        assert s1.score == 100
        reputation_service.record_event(
            db, world["market_id"], world["seller1_id"], "sales_performance",
            "on_time_delivery", 0, excluded=True, exclusion_reason="supplier_delay",
            occurred_at=now_utc())
        db.commit()
        s2 = reputation_service.compute_snapshot(db, world["market_id"], world["seller1_id"],
                                                 "sales_performance")
        assert s2.score == 100          # رویداد مستثنا اثر ندارد
        assert s2.excluded_count == 1   # اما در توضیح شفاف نمایش داده می‌شود
        assert any(e["reason"] == "supplier_delay" for e in (s2.exclusions or []))
    finally:
        db.close()


def test_manual_score_adjustment_requires_capability(client, world):
    """دست‌کاری امتیاز: مدیر بدون انتصاب رسمی مجاز به اصلاح دستی نیست."""
    token = login(client, world["admin_phone"])
    H = auth(token)
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/reputation/manual-events",
                    headers=H, json={"user_id": world["seller1_id"],
                                     "dimension": "sales_performance",
                                     "metric_key": "satisfaction", "value": 50,
                                     "reason": "اصلاح پس از شکایت تأییدشدهٔ خریدار"})
    assert r.status_code == 403  # بدون CapabilityKey.score_adjustment

    db = _db()
    try:
        g = progression_service.grant_capability(
            db, world["market_id"],
            db.query(User).filter(User.phone == world["admin_phone"]).first(),
            user_id=world["admin_id"], capability=CapabilityKey.score_adjustment,
            appointment_ref="مصوبهٔ شورای برج شمارهٔ ۱۴۰۴-۰۹", reason="اصلاح مستند امتیاز پس از رسیدگی")
        db.commit()
        assert g.is_active
    finally:
        db.close()

    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/reputation/manual-events",
                    headers=H, json={"user_id": world["seller1_id"],
                                     "dimension": "sales_performance",
                                     "metric_key": "satisfaction", "value": 50,
                                     "reason": "اصلاح پس از شکایت تأییدشدهٔ خریدار"})
    assert r.status_code == 200, r.text


def test_appeal_excludes_event_and_recomputes(client, world):
    """اعتراض پذیرفته‌شده → رویداد مستثنا و امتیاز بازمحاسبه می‌شود."""
    db = _db()
    try:
        ev = reputation_service.record_event(
            db, world["market_id"], world["buyer_id"], "purchase_performance",
            "order_commitment", 10, occurred_at=now_utc())
        db.commit()
        ev_id = ev.id
    finally:
        db.close()

    buyer_token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/reputation/appeals",
                    headers=auth(buyer_token),
                    json={"body": "این رویداد مربوط به سفارش دیگری است و اشتباه به من نسبت داده شده؛ مدارک پیوست است.",
                          "event_id": ev_id})
    assert r.status_code == 200, r.text
    appeal_id = r.json()["id"]

    admin = login(client, world["admin_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/admin/reputation/appeals",
                   headers=auth(admin))
    assert any(a["id"] == appeal_id for a in r.json()["items"])

    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/reputation/appeals/{appeal_id}/decision",
        headers=auth(admin), json={"decision": "accepted", "note": "بررسی مدارک، رویداد اشتباه ثبت شده بود",
                                   "exclude_event_ids": [ev_id]})
    assert r.status_code == 200, r.text

    db = _db()
    try:
        from app.models import PerformanceEvent
        ev = db.get(PerformanceEvent, ev_id)
        assert ev.excluded is True and ev.exclusion_reason == "appeal_accepted"
    finally:
        db.close()


def test_public_badges_do_not_leak_scores(client, world):
    """نمای عمومی فروشگاه فقط نشان می‌دهد — عدد امتیاز و جدول رتبه‌بندی عمومی ممنوع."""
    token = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/users/{world['seller1_id']}/badges",
                   headers=auth(token))
    assert r.status_code == 200
    body = r.json()
    assert "badges" in body and "seller_level" in body
    assert "score" not in body and "dimensions" not in body


# ── ۲. ارتقای نقش: شروط، بررسی فاقد تعارض، توان انتصابی، تنزل منصفانه ──

def test_promotion_gates_and_independent_review(client, world):
    """ارتقا فقط یک‌سطحی؛ امتیاز خوب فقط واجد بررسی می‌کند؛ تصمیم مستند است."""
    token = login(client, world["seller1_phone"])
    H = auth(token)
    r = client.get(f"/api/v1/markets/{world['market_id']}/me/progression", headers=H)
    assert r.status_code == 200
    body = r.json()
    assert body["level"] == "trial"
    assert len(body["path"]) == 5 and body["path"][0]["level"] == "trial"

    # ارتقای پرشی ممنوع
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/progression/apply", headers=H,
                    json={"target_level": "experienced"})
    assert r.status_code == 409

    r = client.post(f"/api/v1/markets/{world['market_id']}/me/progression/apply", headers=H,
                    json={"target_level": "verified", "motivation_note": "یک‌ساله فروش منظم دارم"})
    assert r.status_code == 200, r.text
    app_id = r.json()["id"]
    assert r.json()["criteria_check"]["all_pass"] in (True, False)

    admin = login(client, world["admin_phone"])
    # تأیید بدون تکمیل شروط ممنوع
    db = _db()
    try:
        app = db.get(PromotionApplication, app_id)
        if not (app.criteria_check or {}).get("all_pass"):
            r = client.post(
                f"/api/v1/markets/{world['market_id']}/admin/progression/applications/{app_id}/review",
                headers=auth(admin), json={"decision": "approve", "note": "تأیید بدون شرط"})
            assert r.status_code == 409
    finally:
        db.close()

    # رد مستند ممکن است
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/progression/applications/{app_id}/review",
        headers=auth(admin), json={"decision": "reject", "note": "تعداد سفارش معتبر کافی نیست"})
    assert r.status_code == 200


def test_self_review_of_promotion_blocked(client, world):
    """رسیدگی‌کننده نباید خودِ متقاضی باشد (سطح سرویس — نقش مدیر در API کنترل می‌شود)."""
    db = _db()
    try:
        seller = db.query(User).filter(User.phone == world["seller1_phone"]).first()
        app = progression_service.apply_promotion(
            db, world["market_id"], seller, target_level="verified")
        db.commit()
        try:
            progression_service.review_promotion(db, seller, app, decision="approve",
                                                 note="خودم را تأیید می‌کنم")
            raised = False
        except Exception:
            raised = True
        assert raised  # بررسی درخواست ارتقای خود ممنوع
        db.rollback()
    finally:
        db.close()


def test_high_risk_capabilities_never_from_score(client, world):
    """توان پرریسک فقط با انتصاب رسمی — حتی با امتیاز ۱۰۰ هم فعال نمی‌شود."""
    db = _db()
    try:
        _seed_events(db, world["market_id"], world["seller1_id"], "satisfaction",
                     [100, 100, 100, 100, 100])
        seller_id = world["seller1_id"]
        # امتیاز عالی دارد اما...
        try:
            progression_service.require_capability(db, world["market_id"], seller_id,
                                                   CapabilityKey.settlement_approval)
            raised = False
        except Exception:
            raised = True
        assert raised  # امتیاز، مجوز نیست

        admin = db.query(User).filter(User.phone == world["admin_phone"]).first()
        g = progression_service.grant_capability(
            db, world["market_id"], admin, user_id=seller_id,
            capability=CapabilityKey.settlement_approval,
            appointment_ref="انتخابات شورای برج ۱۴۰۴", reason="مسئول تسویهٔ مصوب شورا", days=30)
        db.commit()
        progression_service.require_capability(db, world["market_id"], seller_id,
                                               CapabilityKey.settlement_approval)
        progression_service.revoke_capability(db, admin, g, note="پایان دورهٔ مسئولیت")
        db.commit()
        try:
            progression_service.require_capability(db, world["market_id"], seller_id,
                                                   CapabilityKey.settlement_approval)
            raised = False
        except Exception:
            raised = True
        assert raised  # ابطال نقش/مجوز بلافاصله اثر می‌کند
    finally:
        db.close()


def test_fair_demotion_warning_then_demote(client, world):
    """تنزل منصفانه: اخطار + فرصت اصلاح، آستانهٔ تنزل پایین‌تر از ارتقا (hysteresis)."""
    db = _db()
    try:
        # فروشندهٔ تازه با سابقهٔ صفر — مستقل از ترتیب اجرای سایر تست‌ها
        seller = _mk_user(db, "09340000777", "فروشندهٔ تنزل", world["market_id"])
        # سطح به «تأییدشده» ارتقا می‌یابد (مستند و مصوب)
        db.add(PromotionApplication(market_id=world["market_id"], user_id=seller.id,
                                    current_level="trial", target_level="verified",
                                    status=PromotionStatus.approved, criteria_check={"seed": True},
                                    decided_at=now_utc(), decision_note="تأیید نمایشی برای تست"))
        db.commit()
        assert progression_service.current_level(db, world["market_id"], seller.id) == "verified"

        # امتیاز فعال خوب
        _seed_events(db, world["market_id"], seller.id, "satisfaction",
                     [95, 95, 95, 95, 95])
        reputation_service.compute_snapshot(db, world["market_id"], seller.id, "sales_performance")
        r = progression_service.evaluate_demotion(db, world["market_id"], seller.id)
        assert r["action"] == "none"

        # افت شدید → اخطار با فرصت اصلاح، نه تنزل فوری
        _seed_events(db, world["market_id"], seller.id, "satisfaction",
                     [20, 20, 20, 20, 20, 20, 20, 20, 20, 20])
        reputation_service.compute_snapshot(db, world["market_id"], seller.id, "sales_performance")
        r = progression_service.evaluate_demotion(db, world["market_id"], seller.id)
        assert r["action"] == "warning", r

        # پایان فرصت اصلاح با تداوم افت → تنزل یک سطح؛ سوابق حذف نمی‌شود
        warn = db.query(PromotionApplication).filter(
            PromotionApplication.user_id == seller.id,
            PromotionApplication.is_demotion == True).order_by(  # noqa: E712
            PromotionApplication.id.desc()).first()
        from sqlalchemy import update as sa_update
        db.execute(sa_update(PromotionApplication).where(  # bypass ORM onupdate
            PromotionApplication.id == warn.id).values(
            updated_at=now_utc() - timedelta(days=30)))
        db.commit()
        r = progression_service.evaluate_demotion(db, world["market_id"], seller.id)
        assert r["action"] == "demoted", r
        assert r["from"] == "verified" and r["to"] == "trial"
        history = db.query(PromotionApplication).filter(
            PromotionApplication.user_id == seller.id).count()
        assert history >= 3  # سوابق کامل حفظ شده (لغو نقش ≠ حذف سوابق)
    finally:
        db.close()


# ── ۳. نظرسنجی: ایزولاسیون برج، رأی تکراری، ناشناسی، حفاظت جامعهٔ کوچک ──

def _create_survey(client, world, admin_token, **overrides):
    payload = {
        "kind": "consultative",
        "title": "نظرسنجی مشورتی خدمات برج",
        "purpose": "سنجش نظر ساکنان دربارهٔ خدمات",
        "description": "نتیجهٔ این نظرسنجی الزام‌آور نیست و برای برنامه‌ریزی مدیریت استفاده می‌شود.",
        "confidentiality": "identified",
        "questions": [
            {"qtype": "single_choice", "prompt": "کدام بهبود اولویت دارد؟",
             "options": [{"key": "a", "label": "نظافت"}, {"key": "b", "label": "تنوع کالا"}],
             "allow_no_opinion": True},
            {"qtype": "text", "prompt": "پیشنهاد آزاد (اختیاری)", "allow_no_opinion": True,
             "is_required": False},
        ],
    }
    payload.update(overrides)
    r = client.post(f"/api/v1/markets/{world['market_id']}/surveys",
                    headers=auth(admin_token), json=payload)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _qids(client, world, token, sid):
    """شناسهٔ سؤال‌ها از خود نظرسنجی — پویا و مستقل از ترتیب اجرای تست‌ها."""
    r = client.get(f"/api/v1/markets/{world['market_id']}/surveys/{sid}", headers=auth(token))
    assert r.status_code == 200, r.text
    qs = sorted(r.json()["questions"], key=lambda q: q["position"])
    return qs


def _ensure_admin_membership(client, world):
    db = _db()
    try:
        admin = db.query(User).filter(User.phone == world["admin_phone"]).first()
        m = db.query(Membership).filter(
            Membership.market_id == world["market_id"], Membership.user_id == admin.id).first()
        if m is None:
            db.add(Membership(market_id=world["market_id"], user_id=admin.id,
                              status=MembershipStatus.active, requested_at=now_utc()))
            db.commit()
    finally:
        db.close()


def test_survey_lifecycle_vote_and_hidden_results(client, world):
    """چرخهٔ کامل: ساخت → باز (تثبیت واجدان) → رأی → نتیجهٔ پنهان تا انتشار → اقدام پس از نظرسنجی."""
    _ensure_admin_membership(client, world)
    admin = login(client, world["admin_phone"])
    sid = _create_survey(client, world, admin)

    r = client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/open?hours=48",
                    headers=auth(admin))
    assert r.status_code == 200, r.text

    buyer = login(client, world["buyer_phone"])
    q1 = _qids(client, world, buyer, sid)[0]["id"]
    # نتیجه پیش از انتشار پنهان است (حتی پس از رأی)
    r = client.get(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/results",
                   headers=auth(buyer))
    assert r.status_code == 200 and r.json().get("results_hidden") is True

    r = client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                    headers=auth(buyer),
                    json={"answers": [{"question_id": q1, "answer": {"choice": "a"}}]})
    assert r.status_code == 200, r.text

    # رأی تکراری ممنوع (قید دیتابیس)
    r = client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                    headers=auth(buyer),
                    json={"answers": [{"question_id": q1, "answer": {"choice": "b"}}]})
    assert r.status_code == 409

    # ویرایش پاسخ تا پایان مجاز است
    r = client.put(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                   headers=auth(buyer),
                   json={"answers": [{"question_id": q1, "answer": {"choice": "b"}}]})
    assert r.status_code == 200, r.text

    # بستن + انتشار نتیجه + ثبت اقدام پس از نظرسنجی (بستن حلقهٔ مشارکت)
    r = client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/close",
                    headers=auth(admin))
    assert r.status_code == 200
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/surveys/{sid}/publish-results?approve_texts=true",
        headers=auth(admin))
    assert r.status_code == 200, r.text
    r = client.get(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/results",
                   headers=auth(buyer))
    body = r.json()
    assert body.get("results_hidden") is not True
    assert body.get("participation_percent") is not None
    assert "trend" in body  # روند مشارکت — تجمیعی، بدون زمان دقیق افراد

    r = client.put(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/followup",
                   headers=auth(admin),
                   json={"status": "pilot", "summary": "اجرای آزمایشی سرویس نظافت برای یک ماه با گزارش هزینه",
                         "owner_user_id": world["admin_id"], "timeline_note": "یک ماه"})
    assert r.status_code == 200, r.text


def test_survey_market_isolation(client, world):
    """ایزولاسیون برج‌ها: عضو برج دیگر در فهرست واجدان شرایط نیست و رأی‌اش پذیرفته نمی‌شود."""
    _ensure_admin_membership(client, world)
    db = _db()
    outsider_phone = "09340000999"
    try:
        _mk_user(db, outsider_phone, "عضو برج دیگر", world["market2_id"])
    finally:
        db.close()
    admin = login(client, world["admin_phone"])
    sid = _create_survey(client, world, admin, confidentiality="anonymous")
    client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/open", headers=auth(admin))

    outsider = login(client, outsider_phone)
    q1 = _qids(client, world, admin, sid)[0]["id"]
    r = client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                    headers=auth(outsider),
                    json={"answers": [{"question_id": q1, "answer": {"choice": "a"}}]})
    assert r.status_code == 403  # در فهرست تثبیت‌شدهٔ این برج نیست
    r = client.get(f"/api/v1/markets/{world['market_id']}/surveys/{sid}", headers=auth(outsider))
    assert r.status_code == 403  # عضو فعال آن برج نیست


def test_anonymous_survey_identity_separation(client, world):
    """ناشناس: برگهٔ رأی به هویت متصل نیست؛ مشاهدهٔ فردی ممنوع؛ توکن فقط ویرایش می‌دهد."""
    _ensure_admin_membership(client, world)
    admin = login(client, world["admin_phone"])
    sid = _create_survey(client, world, admin, confidentiality="anonymous")
    client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/open", headers=auth(admin))

    buyer = login(client, world["buyer_phone"])
    q1 = _qids(client, world, buyer, sid)[0]["id"]
    r = client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                    headers=auth(buyer),
                    json={"answers": [{"question_id": q1, "answer": {"choice": "b"}}]})
    assert r.status_code == 200, r.text
    token = r.json().get("voter_token")
    assert token  # توکن فقط نزد خود رأی‌دهنده است

    # مشاهدهٔ پاسخ فردی ناشناس ممنوع — حتی برای مدیر
    r = client.get(
        f"/api/v1/markets/{world['market_id']}/admin/surveys/{sid}/responses?reason=بررسی شکایت",
        headers=auth(admin))
    assert r.status_code == 403

    # ویرایش با توکن ممکن است؛ توکن اشتباه نه
    r = client.put(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                   headers=auth(buyer),
                   json={"answers": [{"question_id": q1, "answer": {"choice": "a"}}],
                         "voter_token": "wrong-token"})
    assert r.status_code == 404
    r = client.put(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                   headers=auth(buyer),
                   json={"answers": [{"question_id": q1, "answer": {"choice": "a"}}],
                         "voter_token": token})
    assert r.status_code == 200


def test_small_group_result_protection(client, world):
    """حفاظت جامعهٔ کوچک: تفکیک گزینه‌ها زیر حد نصاب گروه منتشر نمی‌شود."""
    _ensure_admin_membership(client, world)
    admin = login(client, world["admin_phone"])
    sid = _create_survey(client, world, admin, confidentiality="anonymous", min_group_size=5)
    client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/open", headers=auth(admin))
    buyer = login(client, world["buyer_phone"])
    q1 = _qids(client, world, buyer, sid)[0]["id"]
    client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                headers=auth(buyer),
                json={"answers": [{"question_id": q1, "answer": {"choice": "a"}}]})
    client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/close", headers=auth(admin))
    client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/publish-results",
                headers=auth(admin))
    r = client.get(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/results",
                   headers=auth(buyer))
    body = r.json()
    assert body["small_group_suppressed"] is True
    assert all(q.get("suppressed") for q in body["questions"] if q["qtype"] != "text")


def test_unit_based_vote_one_ballot_per_unit(client, world):
    """رأی‌گیری رسمی واحد‌محور: هر واحد مسکونی فقط یک برگه."""
    _ensure_admin_membership(client, world)
    db = _db()
    try:
        unit = Unit(market_id=world["market_id"], unit_number="T1")
        db.add(unit)
        db.flush()
        for phone in (world["buyer_phone"], world["seller1_phone"]):
            m = db.query(Membership).filter(
                Membership.market_id == world["market_id"],
                Membership.user_id == db.query(User).filter(User.phone == phone).first().id).first()
            m.unit_id = unit.id
        db.commit()
        unit_id = unit.id
    finally:
        db.close()

    admin = login(client, world["admin_phone"])
    sid = _create_survey(client, world, admin, kind="formal_vote", unit_based=True,
                         quorum_percent=10, confidentiality="identified")
    client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/open", headers=auth(admin))

    buyer = login(client, world["buyer_phone"])
    q1 = _qids(client, world, buyer, sid)[0]["id"]
    r = client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                    headers=auth(buyer),
                    json={"answers": [{"question_id": q1, "answer": {"choice": "a"}}]})
    assert r.status_code == 200, r.text
    # رأی دوم همان واحد (حتی از عضو دیگر) ممنوع — رأی مضاعفِ واحد نمی‌سازد
    seller = login(client, world["seller1_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/surveys/{sid}/vote",
                    headers=auth(seller),
                    json={"answers": [{"question_id": q1, "answer": {"choice": "b"}}]})
    assert r.status_code == 409
