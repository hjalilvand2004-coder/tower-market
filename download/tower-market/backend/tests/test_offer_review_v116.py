"""داوری و پذیرش عرضه (v1.16) — نصاب، تعارض منافع، الزام ایمنی، نسخه‌بندی، تأیید مدیر و اعتراض."""
import pytest

from app.core.security import now_utc
from tests.conftest import auth, login
from tests.v116_common import (API, db, full_review_accept, new_offer, pending_approval_id,
                               setup_review)

APIV = API


@pytest.fixture()
def admin_token(client, world):
    return login(client, world["admin_phone"])


@pytest.fixture()
def s1_token(client, world):
    return login(client, world["seller1_phone"])


@pytest.fixture()
def s2_token(client, world):
    return login(client, world["seller2_phone"])


def _vote(client, world, phone, cid, vote="accept", criteria=None):
    t = login(client, phone)
    r = client.post(f"{APIV}/governance/offer-review-cases/{cid}/votes", headers=auth(t),
                    json={"vote": vote, "criteria_results": criteria or {
                        "legality_safety": "pass", "coi_resources": "pass"}})
    return r


def test_happy_path_panel_accepts_then_publish(client, world, admin_token, s1_token):
    """گردش کامل: پرونده ← تخصیص ← رأی مستقل ← جمع‌بندی ← انتشار همان نسخهٔ تأییدشده."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=1)
    r = client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                    headers=auth(s1_token))
    assert r.status_code == 200, r.text
    cid = full_review_accept(client, w, admin_token, offer["id"])
    r = client.get(f"{APIV}/governance/offer-review-cases/{cid}", headers=auth(admin_token))
    assert r.status_code == 200
    assert r.json()["status"] == "finalized"
    aid = pending_approval_id(client, admin_token, w["market_id"], "offer", offer["id"])
    assert aid is not None
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/approvals/{aid}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 200, r.text


def test_rejected_case_blocks_publish_and_seller_sees_reason(client, world, admin_token, s1_token):
    """عدم پذیرش با دلیل روشن؛ انتشار مسدود؛ فروشنده وضعیت و مسیر اعتراض را می‌بیند."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    s_token = s1_token
    setup_review(client, w, admin_token)
    r = client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit-for-review",
                    headers=auth(s_token))
    cid = r.json()["case_id"]
    for uid in (w["seller2_id"], w["buyer_id"]):
        client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                    headers=auth(admin_token), json={"user_id": uid, "member_role": "specialist"})
    _vote(client, w, w["seller2_phone"], cid, vote="reject",
          criteria={"legality_safety": "pass", "coi_resources": "pass"})
    _vote(client, w, w["buyer_phone"], cid, vote="reject",
          criteria={"legality_safety": "pass", "coi_resources": "pass"})
    r = client.post(f"{APIV}/governance/offer-review-cases/{cid}/decision",
                    headers=auth(admin_token),
                    json={"outcome": "rejected", "rationale": "شرایط تحویل عملی نیست"})
    assert r.status_code == 200, r.text
    aid = pending_approval_id(client, admin_token, w["market_id"], "offer", offer["id"])
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/approvals/{aid}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 403
    r = client.get(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/review-status",
                   headers=auth(s1_token))
    cases = r.json()["cases"]
    assert cases[0]["status"] == "decided"
    assert cases[0]["decision_note"] == "شرایط تحویل عملی نیست"
    assert cases[0]["criteria"]  # معیارهای بررسی‌شده برای فروشنده مشخص است


def test_beneficiary_and_expired_term_votes_rejected(client, world, admin_token, s1_token):
    """پذیرش: عضو ذی‌نفع یا با دورهٔ تمام‌شده — رأی جدید پذیرفته یا در نصاب شمرده نمی‌شود."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    pid = setup_review(client, w, admin_token)
    r = client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit-for-review",
                    headers=auth(s1_token))
    cid = r.json()["case_id"]
    # تخصیص دو داور برای پروندهٔ باز
    for uid in (w["seller2_id"], w["buyer_id"]):
        client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                    headers=auth(admin_token), json={"user_id": uid, "member_role": "specialist"})
    # ذی‌نفع عرضه نمی‌تواند داور شود — قاعدهٔ تعارض منافع مقدم بر عضویت است
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                    headers=auth(admin_token),
                    json={"user_id": w["seller1_id"], "member_role": "specialist"})
    assert r.status_code == 400
    assert "ذی‌نفع" in r.json()["error"]["message"]
    # عضو بی‌تخصیص رأی نمی‌دهد
    r = _vote(client, w, w["seller1_phone"], cid)
    assert r.status_code == 403
    # دورهٔ انتصاب تمام‌شده: رأی داور تخصیص‌یافته پذیرفته نمی‌شود
    with db() as s:
        from app.models import ReviewPanelTerm, PanelTermStatus
        t = s.query(ReviewPanelTerm).filter_by(panel_id=pid,
                                               status=PanelTermStatus.active).first()
        t.ends_at = now_utc().replace(year=now_utc().year - 1)
        s.commit()
    r = _vote(client, w, w["seller2_phone"], cid)
    assert r.status_code == 403
    assert "دوره" in r.json()["error"]["message"]
    r = client.post(f"{APIV}/governance/offer-review-cases/{cid}/decision",
                    headers=auth(admin_token), json={"outcome": "accepted"})
    assert r.status_code == 409  # نصاب تأمین نشده — تأیید خودکار رخ نمی‌دهد


def test_duplicate_vote_and_quorum(client, world, admin_token, s1_token):
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    setup_review(client, w, admin_token)
    r = client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit-for-review",
                    headers=auth(s1_token))
    cid = r.json()["case_id"]
    client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                headers=auth(admin_token), json={"user_id": w["seller2_id"],
                                                 "member_role": "specialist"})
    _vote(client, w, w["seller2_phone"], cid)
    r = _vote(client, w, w["seller2_phone"], cid)
    assert r.status_code == 409  # رأی نهایی تکراری مجاز نیست
    r = client.post(f"{APIV}/governance/offer-review-cases/{cid}/decision",
                    headers=auth(admin_token), json={"outcome": "accepted"})
    assert r.status_code == 409  # یک رأی < نصاب دو


def test_blocking_safety_cannot_be_overridden_by_price_or_manager(client, world, admin_token,
                                                                  s1_token):
    """پذیرش: مدرک الزامی ایمنی تأیید نشده — قیمت جذاب یا تأیید مدیر مانع را برنمی‌دارد."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    setup_review(client, w, admin_token)
    r = client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit-for-review",
                    headers=auth(s1_token))
    cid = r.json()["case_id"]
    for uid in (w["seller2_id"], w["buyer_id"]):
        client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                    headers=auth(admin_token), json={"user_id": uid, "member_role": "specialist"})
    _vote(client, w, w["seller2_phone"], cid,
          criteria={"legality_safety": "fail", "coi_resources": "pass"})
    _vote(client, w, w["buyer_phone"], cid)
    r = client.post(f"{APIV}/governance/offer-review-cases/{cid}/decision",
                    headers=auth(admin_token), json={"outcome": "accepted"})
    assert r.status_code == 400
    assert "ایمنی" in r.json()["error"]["message"]
    r = client.post(f"{APIV}/governance/offer-review-cases/{cid}/decision",
                    headers=auth(admin_token), json={"outcome": "halted",
                                                     "rationale": "مدرک الزامی ایمنی ناقص"})
    assert r.status_code == 200
    # مدیر نمی‌تواند توقف را به تأیید تبدیل کند
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/manager-approval",
                    headers=auth(admin_token), json={"approve": True})
    assert r.status_code == 400


def test_conflict_declaration_excludes_vote(client, world, admin_token, s1_token):
    """اظهار تعارض پیش از دسترسی — رأی در نصاب شمرده نمی‌شود؛ داور جایگزین لازم است."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    setup_review(client, w, admin_token)
    r = client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit-for-review",
                    headers=auth(s1_token))
    cid = r.json()["case_id"]
    client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                headers=auth(admin_token), json={"user_id": w["seller2_id"],
                                                 "member_role": "specialist"})
    t2 = login(client, w["seller2_phone"])
    r = client.post(f"{APIV}/governance/offer-review-cases/{cid}/conflict", headers=auth(t2),
                    json={"note": "رقیب مستقیم همان کالایم"})
    assert r.status_code == 200
    r = _vote(client, w, w["seller2_phone"], cid)
    assert r.status_code == 403
    r = client.post(f"{APIV}/governance/offer-review-cases/{cid}/decision",
                    headers=auth(admin_token), json={"outcome": "accepted"})
    assert r.status_code == 409  # نصاب بدون داور جایگزین تأمین نمی‌شود


def test_version_change_requires_rereview_minor_typo_does_not(client, world, admin_token, s1_token):
    """پذیرش: نسخهٔ ۳ تأیید شده و فروشنده شرایط نگهداری را در نسخهٔ ۴ عوض می‌کند —
    نسخهٔ ۴ بدون بررسی منتشر نمی‌شود؛ سفارش‌های قبلی به نسخهٔ خود متصل می‌مانند؛
    اصلاح غلط املایی داوری دوباره نمی‌خواهد."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    full_review_accept(client, w, admin_token, offer["id"])
    aid = pending_approval_id(client, admin_token, w["market_id"], "offer", offer["id"])
    client.post(f"{APIV}/markets/{w['market_id']}/admin/approvals/{aid}/approve",
                headers=auth(admin_token), json={})
    with db() as s:
        from app.models import OfferVersion
        versions_before = s.query(OfferVersion).filter_by(offer_id=offer["id"]).count()
    # تغییر مؤثر: شرایط نگهداری
    client.put(f"{APIV}/markets/{w['market_id']}/admin/rules", headers=auth(admin_token),
               json={"commission_percent": 10, "offer_edit_requires_reapproval": True})
    r = client.patch(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}",
                     headers=auth(s1_token),
                     json={"storage_conditions": "نگهداری زیر ۴ درجه، حداکثر ۷۲ ساعت"})
    assert r.status_code == 200, r.text
    aid2 = pending_approval_id(client, admin_token, w["market_id"], "offer_change", offer["id"])
    assert aid2 is not None
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/approvals/{aid2}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 409  # نسخهٔ جدید بدون بررسی مجدد منتشر نمی‌شود
    # داوری مجدد همان نسخهٔ جدید
    full_review_accept(client, w, admin_token, offer["id"])
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/approvals/{aid2}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 200, r.text
    with db() as s:
        from app.models import OfferVersion
        versions_after = s.query(OfferVersion).filter_by(offer_id=offer["id"]).count()
        first = s.query(OfferVersion).filter_by(offer_id=offer["id"]).order_by(
            OfferVersion.id.asc()).first()
        assert versions_after == versions_before + 1
        assert first.payload.get("storage_conditions") != "نگهداری زیر ۴ درجه، حداکثر ۷۲ ساعت"
    # تغییر غیرماهوی: غلط املایی در یادداشت — بدون داوری دوباره منتشر می‌شود
    r = client.patch(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}",
                     headers=auth(s1_token), json={"note": "اصلاح غلط املایی توضیحات"})
    assert r.status_code == 200
    aid3 = pending_approval_id(client, admin_token, w["market_id"], "offer_change", offer["id"])
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/approvals/{aid3}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 200, r.text


def test_manager_final_mode_and_appeal_overturn(client, world, admin_token, s1_token):
    """روش manager_final: توصیهٔ هیئت با تأیید مدیر نهایی می‌شود؛ اعتراض به بازبینی مستقل می‌رود."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    s_token = s1_token
    pid = setup_review(client, w, admin_token, mode="manager_final")
    r = client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit-for-review",
                    headers=auth(s_token))
    cid = r.json()["case_id"]
    # مدیر هماهنگ‌کننده است اما در روش manager_final فقط تأیید نهایی می‌دهد
    for uid in (w["seller2_id"], w["buyer_id"]):
        client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                    headers=auth(admin_token), json={"user_id": uid, "member_role": "specialist"})
    _vote(client, w, w["seller2_phone"], cid)
    _vote(client, w, w["buyer_phone"], cid)
    r = client.post(f"{APIV}/governance/offer-review-cases/{cid}/decision",
                    headers=auth(admin_token), json={"outcome": "accepted"})
    assert r.status_code == 200
    assert r.json()["case_status"] == "awaiting_manager"
    # پیش از تأیید مدیر، انتشار مسدود است
    aid = pending_approval_id(client, admin_token, w["market_id"], "offer", offer["id"])
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/approvals/{aid}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 409
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/manager-approval",
                    headers=auth(admin_token),
                    json={"approve": True, "note": "بدون ذی‌نفعی، تأیید نهایی"})
    assert r.status_code == 200
    assert r.json()["case_status"] == "finalized"
    # اعتراض فروشنده → بازبینی مستقل → برگشت پرونده
    r = client.post(f"{APIV}/markets/{w['market_id']}/seller/offers/{offer['id']}/appeals",
                    headers=auth(s1_token), json={"reason": "شواهد کافی بررسی نشد"})
    assert r.status_code == 200, r.text
    ap_id = r.json()["appeal_id"]
    # مدیرِ تصمیم‌گیرندهٔ اصلی نمی‌تواند بازبین همان تصمیم باشد — بازبینی مستقل لازم است
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-appeals/{ap_id}/resolve",
                    headers=auth(admin_token),
                    json={"resolution": "x", "overturn": True})
    assert r.status_code == 403
    assert "بازبین" in r.json()["error"]["message"]
    super_token = login(client, w["super_phone"])
    r = client.post(f"{APIV}/markets/{w['market_id']}/admin/offer-review-appeals/{ap_id}/resolve",
                    headers=auth(super_token),
                    json={"resolution": "بررسی مجدد شرایط تحویل لازم است", "overturn": True})
    assert r.status_code == 200, r.text
    assert r.json()["case_status"] == "returned"
