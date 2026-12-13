"""اشتراک‌های آزمون v1.16 — سیاست، ریست، داوری و عرضهٔ تازه."""
from app.core.db import SessionLocal

API = "/api/v1"


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def db():
    return SessionLocal()


def publish_rules(client, token: str, market_id: int, rules: list[dict],
                  note: str | None = None) -> int:
    """نسخهٔ سیاست با قواعد داده‌شده می‌سازد و منتشر می‌کند؛ شناسهٔ نسخه را می‌دهد."""
    r = client.post(f"{API}/markets/{market_id}/admin/feature-policies", headers=auth(token),
                    json={"note": note or "آزمون", "rules": rules})
    assert r.status_code == 200, r.text
    vid = r.json()["id"]
    r = client.post(f"{API}/markets/{market_id}/admin/feature-policies/{vid}/publish",
                    headers=auth(token))
    assert r.status_code == 200, r.text
    return vid


def reset_policy(client, token: str, market_id: int) -> None:
    """انتشار نسخهٔ خالی — همهٔ قابلیت‌ها به پیش‌فرض فعال برمی‌گردند."""
    publish_rules(client, token, market_id, [], note="ریست پس از آزمون")


def release_all_constraints(client, token: str) -> None:
    for key in ("retail", "store", "groupbuy", "review", "pricing", "participation"):
        client.put(f"{API}/superadmin/features/{key}/constraint", headers=auth(token),
                   json={"status": None, "release_note": "پایان آزمون"})


def setup_review(client, world: dict, admin_token: str, mode: str = "panel_sufficient",
                 quorum: int = 2, category_id: int | None = None) -> int:
    """هیئت با دورهٔ فعال + اعضا: مدیر=هماهنگ‌کننده، فروشنده۲ و خریدار=داور تخصصی."""
    r = client.post(f"{API}/markets/{world['market_id']}/admin/review-panels",
                    headers=auth(admin_token),
                    json={"title": "هیئت آزمون", "scope_category_ids": [category_id or world["category_id"]],
                          "decision_mode": mode, "quorum_min_votes": quorum,
                          "response_deadline_hours": 48})
    assert r.status_code == 200, r.text
    pid = r.json()["id"]
    r = client.post(f"{API}/markets/{world['market_id']}/admin/review-panels/{pid}/terms",
                    headers=auth(admin_token), json={"days": 30})
    assert r.status_code == 200, r.text
    for uid, role in ((world["admin_id"], "coordinator"),
                      (world["seller2_id"], "specialist"),
                      (world["buyer_id"], "specialist")):
        r = client.post(f"{API}/markets/{world['market_id']}/admin/review-panels/{pid}/members",
                        headers=auth(admin_token), json={"user_id": uid, "member_role": role})
        assert r.status_code == 200, r.text
    return pid


def new_offer(client, world: dict, token: str, *, unit_qty: float | None = None,
              price: int = 900_000, delivery: list[str] | None = None,
              product_key: str = "offer1_id") -> dict:
    """عرضهٔ تازه برای فروشنده — پیش‌نویس؛ شناسهٔ عرضه برمی‌گردد."""
    with db() as s:
        from app.models import Offer
        product_id = s.get(Offer, world[product_key]).product_id
    body = {"product_id": product_id, "price_rials": price, "initial_stock": 5,
            "supply_source": "seller_own", "delivery_methods": delivery or ["door"]}
    if unit_qty is not None:
        body["unit_qty"] = unit_qty
    r = client.post(f"{API}/markets/{world['market_id']}/seller/offers", headers=auth(token),
                    json=body)
    assert r.status_code == 200, r.text
    return r.json()


def activate_offer(client, world: dict, admin_token: str, offer_id: int) -> None:
    """عرضهٔ پیش‌نویس را از مسیر عادی (ارسال + تأیید مدیر) فعال می‌کند."""
    from tests.conftest import login
    from tests.v116_common import auth as _auth, pending_approval_id as _pid
    s_token = login(client, world["seller1_phone"])
    r = client.post(f"{API}/markets/{world['market_id']}/seller/offers/{offer_id}/submit",
                    headers=_auth(s_token))
    assert r.status_code == 200, r.text
    aid = _pid(client, admin_token, world["market_id"], "offer", offer_id)
    assert aid is not None, "درخواست تأیید عرضه یافت نشد"
    r = client.post(f"{API}/markets/{world['market_id']}/admin/approvals/{aid}/approve",
                    headers=_auth(admin_token), json={})
    assert r.status_code == 200, r.text


def pending_approval_id(client, token: str, market_id: int, type_: str,
                        offer_id: int) -> int | None:
    r = client.get(f"{API}/markets/{market_id}/admin/approvals", headers=auth(token),
                   params={"status": "pending", "type": type_})
    for item in r.json().get("items", []):
        if item.get("offer") and item["offer"].get("id") == offer_id:
            return item["id"]
    return None


def full_review_accept(client, world: dict, admin_token: str, offer_id: int,
                       mode: str = "panel_sufficient", quorum: int = 2) -> int:
    """گردش کامل تا پذیرش: هیئت ← ثبت پرونده ← تخصیص دو داور ← دو رأی ← تصمیم."""
    pid = setup_review(client, world, admin_token, mode=mode, quorum=quorum)
    s_token = login_token(client, world, "seller1")
    r = client.post(f"{API}/markets/{world['market_id']}/seller/offers/{offer_id}/submit-for-review",
                    headers=auth(s_token))
    assert r.status_code == 200, r.text
    cid = r.json()["case_id"]
    for uid in (world["seller2_id"], world["buyer_id"]):
        r = client.post(f"{API}/markets/{world['market_id']}/admin/offer-review-cases/{cid}/assignments",
                        headers=auth(admin_token), json={"user_id": uid, "member_role": "specialist"})
        assert r.status_code == 200, r.text
    for phone in (world["seller2_phone"], world["buyer_phone"]):
        t = login_token(client, world, phone)
        r = client.post(f"{API}/governance/offer-review-cases/{cid}/votes", headers=auth(t),
                        json={"vote": "accept",
                              "criteria_results": {"legality_safety": "pass", "coi_resources": "pass"}})
        assert r.status_code == 200, r.text
    r = client.post(f"{API}/governance/offer-review-cases/{cid}/decision", headers=auth(admin_token),
                    json={"outcome": "accepted", "rationale": "بررسی کامل و بدون مانع"})
    assert r.status_code == 200, r.text
    return cid


def login_token(client, world: dict, who: str) -> str:
    from tests.conftest import login
    phone = world[f"{who}_phone"] if not who.startswith("09") else who
    return login(client, phone)
