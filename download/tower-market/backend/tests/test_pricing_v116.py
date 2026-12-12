"""شاهد قیمت بیرونی (v1.16) — تأیید انسانی، واکشی امن، تطبیق، بازه/نمونهٔ واحد/در دسترس نبودن."""
import pytest

from app.core.security import now_utc
from datetime import timedelta
from tests.conftest import auth, login
from tests.v116_common import API, activate_offer, db, new_offer

CMP = "/catalog/offers/{oid}/price-comparison"


@pytest.fixture()
def admin_token(client, world):
    return login(client, world["admin_phone"])


@pytest.fixture()
def s1_token(client, world):
    return login(client, world["seller1_phone"])


@pytest.fixture()
def buyer_token(client, world):
    return login(client, world["buyer_phone"])


def _add_observation(client, world, token, offer_id, *, source_id=None, amount=650_000,
                     currency_text="تومان", size_text=None, brand=None, external_id=None,
                     title="برنج مصرفی روز", url="https://example.com/p/1",
                     shipping_known=False):
    r = client.post(f"{API}/markets/{world['market_id']}/admin/pricing/observations",
                    headers=auth(token),
                    json={"url": url, "product_title": title, "brand_model": brand,
                          "external_id": external_id, "size_text": size_text,
                          "condition": "new", "in_stock": True, "amount": amount,
                          "currency_text": currency_text, "shipping_known": shipping_known,
                          "source_id": source_id, "offer_id": offer_id})
    assert r.status_code == 200, r.text
    return r.json()


def test_submission_requires_human_verification_before_fetch(client, world, admin_token, buyer_token):
    """ثبت لینک → فقط صف بررسی؛ سرور URL را خودکار باز نمی‌کند."""
    w = world
    r = client.post(f"{API}/markets/{w['market_id']}/pricing/link-submissions",
                    headers=auth(buyer_token),
                    json={"url": "https://market.example.org/product/9", "note": "نمونهٔ مشابه"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "pending"
    r = client.get(f"{API}/markets/{w['market_id']}/admin/pricing/submissions",
                   headers=auth(admin_token))
    items = r.json()["items"]
    assert items[0]["status"] == "pending"
    assert items[0]["submitted_by_id"] == w["buyer_id"]  # هویت ثبت‌کننده برای داور
    # بدون تأیید، واکشی انجام نمی‌شود
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/fetch/run",
                    headers=auth(admin_token), json={"source_id": 999999})
    assert r.status_code in (400, 404)


def test_verify_creates_source_and_comparison_messages(client, world, admin_token, buyer_token):
    """تأیید انسانی → منبع؛ بدون شاهد معتبر: پیام «قیمت بیرونی قابل اتکا در دسترس نیست»."""
    w = world
    r = client.post(f"{API}/markets/{w['market_id']}/pricing/link-submissions",
                    headers=auth(buyer_token), json={"url": "https://shop1.example.com/p/1"})
    sid = r.json()["id"]
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/submissions/{sid}/verify",
                    headers=auth(admin_token),
                    json={"source_name": "فروشگاه نمونهٔ ۱", "kind": "manual_link",
                          "base_domain": "shop1.example.com"})
    assert r.status_code == 200, r.text
    src_id = r.json()["source_id"]
    offer = new_offer(client, w, login(client, w["seller1_phone"]), unit_qty=1)
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    assert r.json()["status"] == "unavailable"
    assert "قابل اتکا در دسترس نیست" in r.json()["message"]


def test_unit_and_currency_normalization(client, world, admin_token, buyer_token, s1_token):
    """پذیرش: قیمت بستهٔ ۵ کیلویی برای کالای ۱ کیلویی یا واحد مبهم → وارد بازه نمی‌شود."""
    w = world
    offer5 = new_offer(client, w, s1_token, unit_qty=5, product_key="offer1_id")
    offer1 = new_offer(client, w, s1_token, unit_qty=1, product_key="offer1_id")
    # بستهٔ ۵ کیلویی بیرونی، تطبیق با عرضهٔ ۱ کیلویی → نامطمئن
    obs = _add_observation(client, w, admin_token, offer1["id"], size_text="بستهٔ ۵ کیلویی",
                           amount=650_000, currency_text="تومان")
    assert obs["confidence"] == "uncertain"
    # واحد پول مبهم → نامطمئن حتی با اندازهٔ درست
    obs2 = _add_observation(client, w, admin_token, offer1["id"], size_text="۱ کیلو",
                            amount=120_000, currency_text="قیمت سایت")
    assert obs2["currency"] is None and obs2["amount_toman"] is None
    assert obs2["confidence"] == "uncertain"
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer1['id'])}",
                   headers=auth(buyer_token))
    assert r.json()["status"] == "unavailable"  # نامطمئن وارد بازهٔ عمومی نمی‌شود
    # اندازهٔ هم‌مشخص و ارز روشن → قابل‌مقایسه
    obs3 = _add_observation(client, w, admin_token, offer5["id"], size_text="۵ کیلوگرم",
                            amount=650_000, currency_text="تومان")
    assert obs3["confidence"] in ("comparable", "exact")
    assert obs3["amount_toman"] == 650_000


def test_range_single_sample_and_none_messages(client, world, admin_token, buyer_token, s1_token):
    """دو شاهد مستقل → بازه با تعداد منبع؛ یک شاهد → «یک نمونهٔ قیمت»؛ صفر → پیام."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=5, product_key="offer1_id")
    activate_offer(client, w, admin_token, offer["id"])
    # دو منبع مستقل
    for i, (name, domain, amount) in enumerate([
            ("فروشگاه الف", "shopa.example.com", 620_000),
            ("فروشگاه ب", "shopb.example.com", 690_000)], start=1):
        r = client.post(f"{API}/markets/{w['market_id']}/pricing/link-submissions",
                        headers=auth(buyer_token),
                        json={"url": f"https://{domain}/p/{i}"})
        assert r.status_code == 200, r.text
        sid = r.json()["id"]
        r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/submissions/{sid}/verify",
                        headers=auth(admin_token),
                        json={"source_name": name, "kind": "manual_link", "base_domain": domain})
        src_id = r.json()["source_id"]
        _add_observation(client, w, admin_token, offer["id"], source_id=src_id,
                         amount=amount, currency_text="تومان", size_text="۵ کیلو",
                         url=f"https://{domain}/p/{i}", shipping_known=(i == 1))
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    data = r.json()
    assert data["status"] == "range"
    assert data["sources_count"] == 2
    assert data["min_toman"] == 620_000 and data["max_toman"] == 690_000
    assert "هزینهٔ ارسال بعضی منابع نامشخص" in (data.get("shipping_note") or "")
    # فقط یک شاهد معتبر → «یک نمونهٔ قیمت» نه «بازهٔ بازار»
    with db() as s:
        from app.models import ProductPriceMatch
        m = s.query(ProductPriceMatch).order_by(ProductPriceMatch.id.desc()).first()
        m.is_active = False
        s.commit()
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    data = r.json()
    assert data["status"] == "single_sample"
    assert "یک نمونه" in data["message"]


def test_safe_fetch_blocks_disallowed_destination_and_runs_allowed(client, world, admin_token,
                                                                   buyer_token, s1_token,
                                                                   monkeypatch):
    """پذیرش: مقصد نامجاز یا تغییرمسیر خارج از فهرست → واکشی انجام نمی‌شود؛ خرید مختل نمی‌شود."""
    from app.services import pricing_service
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=5, product_key="offer1_id")
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/sources",
                    headers=auth(admin_token),
                    json={"name": "منبع مصوب", "kind": "allowed_crawl",
                          "base_domain": "partner.example.com"})
    src_id = r.json()["id"]
    # مقصد خارج از فهرست مجاز → کار شکست می‌خورد و هیچ مشاهده‌ای ثبت نمی‌شود
    with db() as s:
        from app.models import PriceObservation
        before = s.query(PriceObservation).count()
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/fetch/run",
                    headers=auth(admin_token),
                    json={"source_id": src_id, "url": "https://evil.example.net/item"})
    assert r.status_code == 200
    assert r.json()["job_status"] == "failed"
    with db() as s:
        from app.models import PriceObservation
        assert s.query(PriceObservation).count() == before
    # مقصد داخلی/خصوصی هم مسدود است
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/fetch/run",
                    headers=auth(admin_token),
                    json={"source_id": src_id, "url": "http://127.0.0.1:8076/secret"})
    assert r.json()["job_status"] == "failed"
    # مقصد مجاز با محتوای واقع‌نما (mock) → مشاهدهٔ واقعی از دادهٔ منبع
    html = ('<script type="application/ld+json">{"@type":"Product","name":"برنج ۵ کیلویی",'
            '"offers":{"price":650000,"priceCurrency":"IRT"}}</script>')
    monkeypatch.setattr(pricing_service, "fetch_url", lambda url, domains: html)
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/fetch/run",
                    headers=auth(admin_token), json={"source_id": src_id,
                                                     "url": "https://partner.example.com/p/1"})
    assert r.json()["job_status"] == "done"
    assert r.json()["observation_id"]
    with db() as s:
        from app.models import PriceObservation
        obs = s.query(PriceObservation).order_by(PriceObservation.id.desc()).first()
        assert obs.amount == 650_000
        assert obs.confidence == "uncertain"  # بدون اندازه → فقط بررسی داخلی


def test_circuit_breaker_pauses_broken_source(client, world, admin_token, buyer_token):
    """خرابی مکرر → منبع متوقف + هشدار؛ توقف واکشی خرید و داوری را مختل نمی‌کند."""
    from app.services import pricing_service
    w = world
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/sources",
                    headers=auth(admin_token),
                    json={"name": "منبع ناپایدار", "kind": "allowed_crawl",
                          "base_domain": "flaky.example.com"})
    src_id = r.json()["id"]
    for _ in range(3):
        r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/fetch/run",
                        headers=auth(admin_token),
                        json={"source_id": src_id, "url": "https://flaky.example.com/p/1"})
    with db() as s:
        from app.models import PriceSource
        src = s.get(PriceSource, src_id)
        assert src.status == "broken"
        assert src.last_error
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/fetch/run",
                    headers=auth(admin_token),
                    json={"source_id": src_id, "url": "https://flaky.example.com/p/2"})
    assert r.status_code == 409  # توقف واکشی تا بازبینی
    # خرید همچنان کار می‌کند (سفارش آزمایشی بدون خطای ۵xx از مسیر قیمت)
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=w['offer2_id'])}",
                   headers=auth(buyer_token))
    assert r.status_code == 200


def test_stale_observations_excluded_with_visible_state(client, world, admin_token, buyer_token,
                                                        s1_token):
    """پذیرش: منبع از دسترس خارج یا دادهٔ کهنه → وضعیت نمایان؛ خرید و داوری ادامه دارند."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=5, product_key="offer1_id")
    activate_offer(client, w, admin_token, offer["id"])
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/sources",
                    headers=auth(admin_token),
                    json={"name": "منبع کهنه", "kind": "manual_link",
                          "base_domain": "stale.example.com"})
    src_id = r.json()["id"]
    obs = _add_observation(client, w, admin_token, offer["id"], source_id=src_id,
                           amount=700_000, currency_text="تومان", size_text="۵ کیلو",
                           url="https://stale.example.com/p/1")
    with db() as s:
        from app.models import PriceObservation
        o = s.get(PriceObservation, obs["observation_id"])
        o.observed_at = now_utc() - timedelta(days=6)
        s.commit()
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    data = r.json()
    assert data["status"] == "unavailable"
    assert data.get("stale_observations", 0) >= 1  # کهنگی داده نمایان است
    # مشاهدهٔ تازهٔ همان منبع → بازه برمی‌گردد
    _add_observation(client, w, admin_token, offer["id"], source_id=src_id,
                     amount=660_000, currency_text="تومان", size_text="۵ کیلو",
                     url="https://stale.example.com/p/2")
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    assert r.json()["status"] == "single_sample"


def test_show_to_buyer_gate_and_observation_never_changes_offer_price(client, world, admin_token,
                                                                      buyer_token, s1_token):
    """نمایش به خریدار با سیاست کنترل می‌شود؛ مشاهدهٔ قیمت هرگز قیمت عرضه را تغییر نمی‌دهد."""
    w = world
    offer = new_offer(client, w, s1_token, unit_qty=5, product_key="offer1_id")
    activate_offer(client, w, admin_token, offer["id"])
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/sources",
                    headers=auth(admin_token),
                    json={"name": "منبع دستی", "kind": "manual_link",
                          "base_domain": "manual.example.com"})
    src_id = r.json()["id"]
    obs = _add_observation(client, w, admin_token, offer["id"], amount=10_000,
                           currency_text="تومان", size_text="۵ کیلو", source_id=src_id,
                           url="https://manual.example.com/p/1")
    # تطبیق انسانی → نمایش
    r = client.post(f"{API}/markets/{w['market_id']}/admin/pricing/matches/verify",
                    headers=auth(admin_token),
                    json={"observation_id": obs["observation_id"], "offer_id": offer["id"],
                          "confidence": "comparable", "basis": "specs"})
    assert r.status_code == 200
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    assert r.json()["status"] == "single_sample"
    with db() as s:
        from app.models import Offer
        price_before = s.get(Offer, offer["id"]).price_rials
    # انتشار سیاست: نمایش به خریدار خاموش
    r = client.post(f"{API}/markets/{w['market_id']}/admin/feature-policies",
                    headers=auth(admin_token),
                    json={"note": "خاموشی نمایش", "rules": [
                        {"feature_key": "pricing", "op_key": "pricing.show_to_buyer",
                         "scope": "market_default", "status": "disabled"}]})
    vid = r.json()["id"]
    client.post(f"{API}/markets/{w['market_id']}/admin/feature-policies/{vid}/publish",
                headers=auth(admin_token))
    r = client.get(f"{API}/markets/{w['market_id']}{CMP.format(oid=offer['id'])}",
                   headers=auth(buyer_token))
    assert r.json()["enabled"] is False
    with db() as s:
        from app.models import Offer
        assert s.get(Offer, offer["id"]).price_rials == price_before  # قیمت دست‌نخورده
    # ریست سیاست برای آزمون‌های بعدی
    client.post(f"{API}/markets/{w['market_id']}/admin/feature-policies",
                headers=auth(admin_token), json={"note": "ریست", "rules": []})
    r = client.get(f"{API}/markets/{w['market_id']}/admin/feature-policies",
                   headers=auth(admin_token))
    vid = max(r.json()["items"], key=lambda x: x["version_no"])["id"]
    client.post(f"{API}/markets/{w['market_id']}/admin/feature-policies/{vid}/publish",
                headers=auth(admin_token))
