"""کنترل قابلیت‌ها در سطح برج (v1.16) — جداسازی برج، اعمال بک‌اند، توقف عملیات جدید،
پایلوت، نسخه‌دار بودن سیاست و پیش‌نمایش قبل از انتشار."""
import pytest

from app.core.security import now_utc
from tests.conftest import auth, login
from tests.v116_common import API, db, publish_rules, release_all_constraints, reset_policy

D = datetime_kw = None  # noqa — صرفاً برای خوانایی


@pytest.fixture()
def super_token(client, world):
    return login(client, world["super_phone"])


@pytest.fixture()
def admin_token(client, world):
    return login(client, world["admin_phone"])


@pytest.fixture()
def seller1_token(client, world):
    return login(client, world["seller1_phone"])


@pytest.fixture()
def buyer_token(client, world):
    return login(client, world["buyer_phone"])


@pytest.fixture()
def clean_world(client, world, super_token, admin_token):
    """پس از هر آزمونِ محدودکننده، سیاست و محدودیت‌ها به پیش‌فرض برمی‌گردند."""
    yield world
    reset_policy(client, admin_token, world["market_id"])
    release_all_constraints(client, super_token)


def _cap(client, token, market_id):
    r = client.get(f"{API}/me/capabilities", headers=auth(token), params={"market_id": market_id})
    assert r.status_code == 200, r.text
    return {op["key"]: op for f in r.json()["features"] for op in f["ops"]}


# ── محدودیت سراسری ابرمدیر ──

def test_superadmin_constraint_blocks_and_isolates(client, clean_world, super_token, buyer_token):
    w = clean_world
    r = client.put(f"{API}/superadmin/features/store/constraint", headers=auth(super_token),
                   json={"status": "disabled", "reason": "توقف فنی فروشگاه برای بازبینی امنیتی"})
    assert r.status_code == 200, r.text

    caps = _cap(client, buyer_token, w["market_id"])
    assert caps["reserve_window"]["allowed"] is False
    assert "سراسری" in caps["reserve_window"]["reason"]

    # برج دوم هم همین محدودیت سراسری را می‌بیند — محدودیت سراسری بر تنظیم برج مقدم است
    with db() as s:
        from app.models import Membership, MembershipStatus
        if s.query(Membership).filter_by(market_id=w["market2_id"], user_id=w["buyer_id"]).first() is None:
            s.add(Membership(market_id=w["market2_id"], user_id=w["buyer_id"],
                             status=MembershipStatus.active, requested_at=now_utc()))
            s.commit()
    caps2 = _cap(client, buyer_token, w["market2_id"])
    assert caps2["reserve_window"]["allowed"] is False
    assert "سراسری" in caps2["reserve_window"]["reason"]

    # رفع محدودیت با دلیل
    r = client.put(f"{API}/superadmin/features/store/constraint", headers=auth(super_token),
                   json={"status": None, "release_note": "بازبینی کامل شد"})
    assert r.status_code == 200
    caps = _cap(client, buyer_token, w["market_id"])
    assert caps["reserve_window"]["allowed"] is True


def test_market_admin_cannot_set_global_constraint(client, clean_world, admin_token):
    r = client.put(f"{API}/superadmin/features/retail/constraint", headers=auth(admin_token),
                   json={"status": "disabled", "reason": "تلاش مدیر برج"})
    assert r.status_code == 403


def test_constraint_requires_reason(client, clean_world, super_token):
    r = client.put(f"{API}/superadmin/features/retail/constraint", headers=auth(super_token),
                   json={"status": "disabled", "reason": ""})
    assert r.status_code == 400


# ── سیاست نسخه‌دار برج و اعمال بک‌اند ──

def test_hidden_card_is_not_api_bypass(client, clean_world, admin_token, seller1_token):
    """پذیرش: کارت پنهان است اما فروشنده مستقیم API را فراخوانی می‌کند → همان محدودیت."""
    w = clean_world
    publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "retail", "op_key": "retail.create_offer", "scope": "market_default",
         "status": "disabled", "note": "توقف موقت فروش خرد"}])
    r = client.post(f"{API}/markets/{w['market_id']}/seller/offers", headers=auth(seller1_token),
                    json={"product_id": 1, "price_rials": 100_000})
    assert r.status_code == 403
    assert "غیرفعال" in r.json()["error"]["message"]
    caps = _cap(client, seller1_token, w["market_id"])
    assert caps["create_offer"]["allowed"] is False
    assert caps["create_offer"]["reason"]


def test_policy_isolated_per_tower(client, clean_world, admin_token, buyer_token):
    """پذیرش: مدیر برج اول قابلیت را محدود می‌کند؛ برج دوم تغییر نمی‌کند و دسترسی هم ندارد."""
    w = clean_world
    publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "groupbuy", "op_key": "groupbuy.create_campaign",
         "scope": "market_default", "status": "disabled"}])
    caps1 = _cap(client, buyer_token, w["market_id"])
    assert caps1["create_campaign"]["allowed"] is False

    # مدیر برج اول روی برج دوم صلاحیت ندارد
    r = client.get(f"{API}/markets/{w['market2_id']}/admin/feature-policies", headers=auth(admin_token))
    assert r.status_code == 403

    with db() as s:
        from app.models import Membership, MembershipStatus
        if s.query(Membership).filter_by(market_id=w["market2_id"], user_id=w["buyer_id"]).first() is None:
            s.add(Membership(market_id=w["market2_id"], user_id=w["buyer_id"],
                             status=MembershipStatus.active, requested_at=now_utc()))
            s.commit()
    caps2 = _cap(client, buyer_token, w["market2_id"])
    assert caps2["create_campaign"]["allowed"] is True


def test_new_ops_paused_keeps_non_new_ops(client, clean_world, admin_token):
    """توقف عملیات جدید: رزرو جدید متوقف؛ عملیات جاری (نگهداری موقت) مسیر مستقل دارد."""
    w = clean_world
    publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "store", "op_key": "store.reserve_window",
         "scope": "market_default", "status": "new_ops_paused",
         "note": "رزرو جدید متوقف؛ تحویل اقلام موجود ادامه دارد"}])
    from app.services import feature_service
    with pytest.raises(Exception) as exc:
        feature_service.assert_op_allowed(db(), w["market_id"], "store.reserve_window", role="buyer")
    assert "متوقف" in str(exc.value)
    # عملیات غیر «جدید» بلاک نمی‌شود
    feature_service.assert_op_allowed(db(), w["market_id"], "store.hold_items", role="buyer")


def test_pilot_only_requires_active_enrollment(client, clean_world, admin_token):
    """فقط‌پایلوت: بدون ثبت پایلوت رد می‌شود؛ با ثبت فعال می‌شود؛ انقضا دوباره می‌بندد."""
    w = clean_world
    publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "store", "op_key": "store.reserve_window",
         "scope": "market_default", "status": "pilot_only"}])
    from app.services import feature_service
    from app.models import FeaturePilotEnrollment
    s = db()
    with pytest.raises(Exception) as exc:
        feature_service.assert_op_allowed(s, w["market_id"], "store.reserve_window", role="buyer")
    assert "پایلوت" in str(exc.value)
    s.add(FeaturePilotEnrollment(market_id=w["market_id"], feature_key="store",
                                 starts_at=now_utc(), template_key="pilot"))
    s.commit()
    feature_service.assert_op_allowed(s, w["market_id"], "store.reserve_window", role="buyer")
    # انقضای پایلوت → توقف دوباره
    p = s.query(FeaturePilotEnrollment).order_by(FeaturePilotEnrollment.id.desc()).first()
    p.ends_at = now_utc().replace(year=now_utc().year - 1)
    s.commit()
    with pytest.raises(Exception):
        feature_service.assert_op_allowed(s, w["market_id"], "store.reserve_window", role="buyer")
    s.close()


def test_ambiguous_conflict_rejected_at_publish(client, clean_world, admin_token):
    """تداخل مبهم هم‌سطح در زمان انتشار رد می‌شود."""
    w = clean_world
    r = client.post(f"{API}/markets/{w['market_id']}/admin/feature-policies",
                    headers=auth(admin_token),
                    json={"note": "تداخل", "rules": [
                        {"feature_key": "retail", "op_key": "retail.publish_offer",
                         "scope": "role", "role": "market_admin", "status": "active"},
                        {"feature_key": "retail", "op_key": "retail.publish_offer",
                         "scope": "category", "category_id": w["category_id"], "status": "disabled"},
                    ]})
    vid = r.json()["id"]
    r = client.post(f"{API}/markets/{w['market_id']}/admin/feature-policies/{vid}/publish",
                    headers=auth(admin_token))
    assert r.status_code == 400
    assert "تداخل" in r.json()["error"]["message"]


def test_role_category_precedence_and_restrictive_tie(client, clean_world, admin_token, seller1_token):
    """قاعدهٔ نقش‌و‌دسته قوی‌تر است؛ هم‌سطح‌ها نتیجهٔ محدودکننده‌تر می‌دهند."""
    w = clean_world
    # نسخهٔ منتشرشده با دو قاعدهٔ هم‌سطحِ هم‌وضعیت (seed مستقیم برای آزمون رفتار زمان اجرا)
    from app.models import FeaturePolicyVersion, FeatureRule, PolicyStatus, RuleScope
    s = db()
    v = FeaturePolicyVersion(market_id=w["market_id"], version_no=99, status=PolicyStatus.published)
    s.add(v)
    s.flush()
    s.add(FeatureRule(policy_version_id=v.id, feature_key="retail", op_key="create_offer",
                      scope=RuleScope.role, role="seller", status="new_ops_paused"))
    s.add(FeatureRule(policy_version_id=v.id, feature_key="retail", op_key="create_offer",
                      scope=RuleScope.category, category_id=w["category_id"], status="new_ops_paused"))
    s.commit()
    from app.services import feature_service
    status, reason = feature_service.effective_status(s, w["market_id"], "retail", "create_offer",
                                                      role="seller", category_id=w["category_id"])
    assert status == "new_ops_paused"  # هم‌سطح → محدودکننده‌تر
    # قاعدهٔ نقش‌و‌دسته بر قاعدهٔ نقش مقدم است
    s.add(FeatureRule(policy_version_id=v.id, feature_key="retail", op_key="accept_new_orders",
                      scope=RuleScope.role_category, role="buyer", category_id=w["category_id"],
                      status="disabled"))
    s.commit()
    status, _ = feature_service.effective_status(s, w["market_id"], "retail", "accept_new_orders",
                                                 role="buyer", category_id=w["category_id"])
    assert status == "disabled"
    s.close()


def test_policy_versions_are_versioned_not_erased(client, clean_world, admin_token):
    """سیاست نسخه‌دار است؛ نسخهٔ قبلی باطل می‌شود ولی حذف نمی‌شود."""
    w = clean_world
    v1 = publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "store", "op_key": "store.pos_sale", "scope": "market_default",
         "status": "pilot_only"}])
    v2 = publish_rules(client, admin_token, w["market_id"], [
        {"feature_key": "store", "op_key": "store.pos_sale", "scope": "market_default",
         "status": "active"}])
    r = client.get(f"{API}/markets/{w['market_id']}/admin/feature-policies", headers=auth(admin_token))
    items = {i["id"]: i for i in r.json()["items"]}
    assert items[v1]["status"] == "retired"
    assert items[v2]["status"] == "published"
    assert items[v1]["rules"]  # سابقه حفظ شده است


def test_preview_shows_before_after_and_affected(client, clean_world, admin_token):
    """پیش‌نمایش قبل از انتشار: تغییر قبل/بعد + اثر بر عملیات جاری."""
    w = clean_world
    r = client.post(f"{API}/markets/{w['market_id']}/admin/feature-policies",
                    headers=auth(admin_token),
                    json={"note": "توقف رزرو", "rules": [
                        {"feature_key": "store", "op_key": "store.reserve_window",
                         "scope": "market_default", "status": "new_ops_paused"}]})
    vid = r.json()["id"]
    r = client.post(f"{API}/markets/{w['market_id']}/admin/feature-policies/{vid}/preview",
                    headers=auth(admin_token))
    assert r.status_code == 200, r.text
    data = r.json()
    change = next(c for c in data["changes"] if c["op_key"] == "reserve_window")
    assert change["before"] == "active" and change["after"] == "new_ops_paused"
    assert "ready_store_packages" in data["affected"]
    assert data["conflicts"] == []
    r = client.post(f"{API}/markets/{w['market_id']}/admin/feature-policies/{vid}/publish",
                    headers=auth(admin_token))
    assert r.status_code == 200


def test_apply_template_creates_draft_and_pilots(client, clean_world, admin_token):
    """الگوهای راه‌اندازی نقطهٔ شروع‌اند — پیش‌نویس + پایلوت ثبت‌شده، بدون انتشار خودکار."""
    w = clean_world
    r = client.post(f"{API}/markets/{w['market_id']}/admin/feature-templates/pilot/apply",
                    headers=auth(admin_token))
    assert r.status_code == 200, r.text
    assert r.json()["template"] == "pilot"
    r = client.get(f"{API}/markets/{w['market_id']}/admin/feature-pilots", headers=auth(admin_token))
    pilots = r.json()["items"]
    assert {p["feature_key"] for p in pilots} >= {"store", "groupbuy", "pricing"}
