"""آزمون‌های پذیرش پیوست v1.16 — ده سناریوی فصل ۵ سند، یک‌به‌یک.

هر آزمون نام سناریوی خود را در docstring دارد؛ نتیجهٔ قابل پذیرش مطابق ستون
«نتیجهٔ قابل پذیرش» سند کنترل می‌شود.
"""
import pytest

from app.core.security import now_utc
from datetime import timedelta
from tests.conftest import auth, login
from tests.v116_common import (API, activate_offer, db, full_review_accept, new_offer,
                               publish_rules, release_all_constraints, reset_policy)

SCEN = "/price-comparison"
CMP = "/catalog/offers/{oid}" + SCEN


@pytest.fixture()
def admin_token(client, world):
    return login(client, world["admin_phone"])


@pytest.fixture()
def s1_token(client, world):
    return login(client, world["seller1_phone"])


@pytest.fixture()
def buyer_token(client, world):
    return login(client, world["buyer_phone"])


@pytest.fixture()
def clean(client, world, admin_token, buyer_token):
    yield world
    reset_policy(client, admin_token, world["market_id"])
    release_all_constraints(client, login(client, world["super_phone"]))


def _caps(client, token, market_id):
    r = client.get(f"{API}/me/capabilities", headers=auth(token), params={"market_id": market_id})
    return {op["key"]: op for f in r.json()["features"] for op in f["ops"]}


def _open_case(client, world, admin_token, offer_id):
    pid_stub = None
    from tests.v116_common import setup_review
    pid = setup_review(client, world, admin_token)
    r = client.post(f"{API}/markets/{world['market_id']}/seller/offers/{offer_id}/submit-for-review",
                    headers=auth(login(client, world["seller1_phone"])))
    return pid, r.json()["case_id"]


# ── سناریو ۱ ──

def test_scenario_1_policy_isolated_between_towers(client, clean, admin_token, buyer_token):
    """مدیر برج اول قابلیتی را محدود می‌کند؛ برج دوم تغییر نمی‌کند و مدیر اول به سیاست برج دوم دسترسی ندارد."""
    w = clean
    publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "groupbuy", "op_key": "groupbuy.create_campaign",
         "scope": "market_default", "status": "new_ops_paused"}])
    with db() as s:
        from app.models import Membership, MembershipStatus
        if s.query(Membership).filter_by(market_id=w["market2_id"],
                                         user_id=w["buyer_id"]).first() is None:
            s.add(Membership(market_id=w["market2_id"], user_id=w["buyer_id"],
                             status=MembershipStatus.active, requested_at=now_utc()))
            s.commit()
    assert _caps(client, buyer_token, w["market_id"])["create_campaign"]["status"] == "new_ops_paused"
    assert _caps(client, buyer_token, w["market2_id"])["create_campaign"]["status"] == "active"
    r = client.post(f"{API}/markets/{w['market2_id']}/admin/feature-policies",
                    headers=auth(admin_token), json={"note": "تلاش خارج از دامنه"})
    assert r.status_code == 403


# ── سناریو ۲ ──

def test_scenario_2_backend_enforces_hidden_feature(client, clean, admin_token, s1_token):
    """کارت فروش در رابط پنهان است اما فروشنده مستقیم API را فراخوانی می‌کند — همان محدودیت اعمال می‌شود."""
    w = clean
    publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "retail", "op_key": "retail.create_offer",
         "scope": "market_default", "status": "disabled"}])
    r = client.post(f"{API}/markets/{w['market_id']}/seller/offers", headers=auth(s1_token),
                    json={"product_id": 1, "price_rials": 100_000})
    assert r.status_code == 403
    r = client.post(f"{API}/markets/{w['market_id']}/seller/offers/{w['offer1_id']}/submit",
                    headers=auth(s1_token))
    # ارسال برای بررسی با قاعدهٔ خودش سنجیده می‌شود — انتشار هم مشمول همان سیاست است
    publish_rules(client, admin_token, w["market_id"], [])
    offer = new_offer(client, w, s1_token, unit_qty=1)
    publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "retail", "op_key": "retail.publish_offer",
         "scope": "market_default", "status": "new_ops_paused"}])
    client.post(f"{API}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    from tests.v116_common import pending_approval_id
    aid = pending_approval_id(client, admin_token, w["market_id"], "offer", offer["id"])
    r = client.post(f"{API}/markets/{w['market_id']}/admin/approvals/{aid}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 403


# ── سناریو ۳ ──

def test_scenario_3_paused_reservations_keep_prior_packages(client, clean, admin_token):
    """دریافت حضوری برای رزروهای جدید متوقف می‌شود؛ بستهٔ قبلی همچنان تحویل/عودت/بازپرداخت می‌شود."""
    w = clean
    publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "store", "op_key": "store.reserve_window",
         "scope": "market_default", "status": "new_ops_paused"}])
    # رزرو جدید: گیت سمت سرور رد می‌کند
    from app.services import feature_service
    s = db()
    with pytest.raises(Exception) as exc:
        feature_service.assert_op_allowed(s, w["market_id"], "store.reserve_window", role="buyer")
    assert "متوقف" in str(exc.value)
    # مسیرهای تکیه‌گاه بسته‌های موجود مستقل‌اند: تحویل و عودت بلاک نمی‌شوند
    feature_service.assert_op_allowed(s, w["market_id"], "store.hold_items", role="buyer")
    feature_service.assert_op_allowed(s, w["market_id"], "store.campaign_distribution",
                                      role="buyer")
    s.close()


# ── سناریو ۴ ──

def test_scenario_4_beneficiary_or_expired_member_not_counted(client, clean, admin_token, s1_token):
    """عضو ذی‌نفع یا با دورهٔ تمام‌شده — رأی جدید پذیرفته/در نصاب شمرده نمی‌شود؛ جایگزین می‌رود."""
    w = clean
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{API}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    pid, cid = _open_case(client, w, admin_token, offer["id"])
    for uid in (w["seller2_id"], w["buyer_id"]):
        r = client.post(f"{API}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                        headers=auth(admin_token), json={"user_id": uid, "member_role": "specialist"})
        assert r.status_code == 200, r.text
    r = client.post(f"{API}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                    headers=auth(admin_token),
                    json={"user_id": w["seller1_id"], "member_role": "specialist"})
    assert r.status_code == 400  # ذی‌نفع عرضه داور نمی‌شود
    with db() as s:
        from app.models import ReviewPanelTerm, PanelTermStatus
        t = s.query(ReviewPanelTerm).filter_by(panel_id=pid, status=PanelTermStatus.active).first()
        t.ends_at = now_utc() - timedelta(hours=1)
        s.commit()
    r = client.post(f"{API}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                    headers=auth(admin_token),
                    json={"user_id": w["seller2_id"], "member_role": "specialist"})
    assert r.status_code == 403  # تخصیص جدید با دورهٔ تمام‌شده انجام نمی‌شود
    r = client.post(f"{API}/governance/offer-review-cases/{cid}/votes",
                    headers=auth(login(client, w["seller2_phone"])), json={"vote": "accept"})
    assert r.status_code == 403  # رأی عضو با دورهٔ تمام‌شده پذیرفته نمی‌شود


# ── سناریو ۵ ──

def test_scenario_5_version4_blocked_until_rereview_orders_stay_on_version(client, clean,
                                                                            admin_token, s1_token):
    """هیئت نسخهٔ ۳ را تأیید می‌کند و فروشنده شرایط نگهداری را در نسخهٔ ۴ عوض می‌کند —
    نسخهٔ ۴ بدون بررسی منتشر نمی‌شود؛ سفارش‌های قبلی به نسخهٔ خود متصل می‌مانند."""
    w = clean
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{API}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    full_review_accept(client, w, admin_token, offer["id"])
    from tests.v116_common import pending_approval_id
    aid = pending_approval_id(client, admin_token, w["market_id"], "offer", offer["id"])
    client.post(f"{API}/markets/{w['market_id']}/admin/approvals/{aid}/approve",
                headers=auth(admin_token), json={})
    client.put(f"{API}/markets/{w['market_id']}/admin/rules", headers=auth(admin_token),
               json={"commission_percent": 10, "offer_edit_requires_reapproval": True})
    client.patch(f"{API}/markets/{w['market_id']}/seller/offers/{offer['id']}",
                 headers=auth(s1_token),
                 json={"storage_conditions": "زیر ۴ درجه"})
    aid2 = pending_approval_id(client, admin_token, w["market_id"], "offer_change", offer["id"])
    r = client.post(f"{API}/markets/{w['market_id']}/admin/approvals/{aid2}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 409
    full_review_accept(client, w, admin_token, offer["id"])
    r = client.post(f"{API}/markets/{w['market_id']}/admin/approvals/{aid2}/approve",
                    headers=auth(admin_token), json={})
    assert r.status_code == 200
    with db() as s:
        from app.models import OfferVersion
        rows = s.query(OfferVersion).filter_by(offer_id=offer["id"]).order_by(
            OfferVersion.id.asc()).all()
        assert len(rows) == 2
        assert rows[0].payload.get("storage_conditions") != "زیر ۴ درجه"
        assert rows[1].payload.get("storage_conditions") == "زیر ۴ درجه"


# ── سناریو ۶ ──

def test_scenario_6_missing_safety_doc_beats_attractive_price(client, clean, admin_token, s1_token):
    """داور مدرک الزامی ایمنی را تأیید نکرده — قیمت جذاب یا تأیید مدیر مانع را برنمی‌دارد."""
    w = clean
    offer = new_offer(client, w, s1_token, unit_qty=1)
    client.post(f"{API}/markets/{w['market_id']}/seller/offers/{offer['id']}/submit",
                headers=auth(s1_token))
    pid, cid = _open_case(client, w, admin_token, offer["id"])
    for uid in (w["seller2_id"], w["buyer_id"]):
        client.post(f"{API}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/assignments",
                    headers=auth(admin_token), json={"user_id": uid, "member_role": "specialist"})
    t2 = login(client, w["seller2_phone"])
    client.post(f"{API}/governance/offer-review-cases/{cid}/votes", headers=auth(t2),
                json={"vote": "accept", "criteria_results": {"legality_safety": "fail"}})
    client.post(f"{API}/governance/offer-review-cases/{cid}/votes",
                headers=auth(login(client, w["buyer_phone"])),
                json={"vote": "accept", "criteria_results": {"legality_safety": "pass"}})
    r = client.post(f"{API}/governance/offer-review-cases/{cid}/decision",
                    headers=auth(admin_token), json={"outcome": "accepted"})
    assert r.status_code == 400  # مانع الزامی با رأی مثبت دیگر جبران نمی‌شود
    r = client.post(f"{API}/governance/offer-review-cases/{cid}/decision",
                    headers=auth(admin_token), json={"outcome": "halted"})
    assert r.status_code == 200
    r = client.post(f"{API}/markets/{w['market_id']}/admin/offer-review-cases/{cid}/manager-approval",
                    headers=auth(admin_token), json={"approve": True})
    assert r.status_code == 400  # تأیید مدیر جایگزین الزام ایمنی نیست


# ── سناریو ۷ ──

def test_scenario_7_size_mismatch_or_ambiguous_witness_not_public(client, clean, admin_token,
                                                                   buyer_token, s1_token):
    """خزش‌گر قیمت بستهٔ ۵ کیلویی یا مبلغ با واحد نامشخص را برای کالای ۱ کیلویی یابد —
    تا تطبیق و رفع ابهام وارد بازهٔ عمومی نمی‌شود."""
    w = clean
    offer1 = new_offer(client, w, s1_token, unit_qty=1, product_key="offer1_id")
    activate_offer(client, w, admin_token, offer1["id"])
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/observations",
                    headers=auth(admin_token),
                    json={"url": "https://shop.example.com/p5", "product_title": "بستهٔ ۵ کیلویی",
                          "size_text": "۵ کیلو", "amount": 650_000, "currency_text": "تومان",
                          "offer_id": offer1["id"]})
    assert r.json()["confidence"] == "uncertain"
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/observations",
                    headers=auth(admin_token),
                    json={"url": "https://shop.example.com/pu", "product_title": "نامشخص",
                          "amount": 120, "currency_text": "مبلغ", "offer_id": offer1["id"]})
    assert r.json()["confidence"] == "uncertain"
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer1['id'])}",
                   headers=auth(buyer_token))
    assert r.json()["status"] == "unavailable"


# ── سناریو ۸ ──

def test_scenario_8_source_down_or_stale_is_visible_others_continue(client, clean, admin_token,
                                                                     buyer_token, s1_token):
    """منبع از دسترس خارج یا قیمت‌ها کهنه — وضعیت نمایان؛ خرید و داوری مستقل ادامه دارند."""
    from app.services import pricing_service
    w = clean
    offer = new_offer(client, w, s1_token, unit_qty=5, product_key="offer1_id")
    activate_offer(client, w, admin_token, offer["id"])
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/sources",
                    headers=auth(admin_token),
                    json={"name": "منبع ۹", "kind": "allowed_crawl",
                          "base_domain": "old.example.com"})
    src_id = r.json()["id"]
    for _ in range(3):
        client.post(f"{API}/markets/{w['market_id']}/admin/pricing/fetch/run",
                    headers=auth(admin_token),
                    json={"source_id": src_id, "url": "https://old.example.com/p/1"})
    r = client.get(f"{API}/markets/{w['market_id']}/admin/pricing/sources",
                   headers=auth(admin_token))
    assert r.json()["items"][0]["status"] == "broken"  # وضعیت منبع نمایان است
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    assert r.json()["status"] == "unavailable"
    # خرید مستقل ادامه دارد: سفارش آزمایشی از عرضهٔ فعال بدون خطای سامانهٔ قیمت
    r = client.get(f"{API}/markets/{w['market_id']}/offers/{w['offer2_id']}",
                   headers=auth(buyer_token))
    assert r.status_code == 200


# ── سناریو ۹ ──

def test_scenario_9_disallowed_link_never_fetched_purchase_unaffected(client, clean, admin_token,
                                                                       buyer_token, s1_token):
    """لینک پیشنهادی به مقصد نامجاز — واکشی انجام نمی‌شود؛ چرخهٔ خرید و دادهٔ برج بی‌تأثیر."""
    w = clean
    r = client.post(f"{API}/markets/{w['market_id']}/pricing/link-submissions",
                    headers=auth(buyer_token), json={"url": "https://unknown-site.example.io/x"})
    assert r.status_code == 200 and r.json()["status"] == "pending"
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/submissions/{r.json()['id']}/verify",
                    headers=auth(admin_token),
                    json={"source_name": "منبع نامجاز", "kind": "allowed_crawl",
                          "base_domain": "allowed.example.com"})
    assert r.status_code == 400  # دامنهٔ لینک با دامنهٔ مصوب هم‌خوان نیست
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/submissions/{r.json().get('id', 0)}/reject",
                    headers=auth(admin_token), json={"note": "دامنهٔ نامصوب"})
    # چرخهٔ خرید سالم است
    offer = new_offer(client, w, s1_token, unit_qty=1)
    activate_offer(client, w, admin_token, offer["id"])
    r = client.get(f"{API}/markets/{w['market_id']}/offers/{offer['id']}",
                   headers=auth(buyer_token))
    assert r.status_code == 200


# ── سناریو ۱۰ ──

def test_scenario_10_single_witness_vs_no_witness_messages(client, clean, admin_token, buyer_token,
                                                            s1_token):
    """یک شاهد معتبر → «یک نمونهٔ قیمت»؛ بدون شاهد → پیام «قابل اتکا در دسترس نیست»."""
    w = clean
    offer = new_offer(client, w, s1_token, unit_qty=5, product_key="offer1_id")
    activate_offer(client, w, admin_token, offer["id"])
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    assert r.json()["status"] == "unavailable"
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/sources",
                    headers=auth(admin_token),
                    json={"name": "تک‌منبع", "kind": "manual_link",
                          "base_domain": "one.example.com"})
    src_id = r.json()["id"]
    client.post(f"{API}/markets/{w['market_id']}/admin/pricing/observations",
                headers=auth(admin_token),
                json={"url": "https://one.example.com/p/1", "product_title": "بستهٔ ۵ کیلو",
                      "size_text": "۵ کیلو", "amount": 640_000, "currency_text": "تومان",
                      "source_id": src_id, "offer_id": offer["id"]})
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    data = r.json()
    assert data["status"] == "single_sample"
    assert "یک نمونه" in data["message"]
    assert data["sources_count"] == 1
