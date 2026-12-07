"""تست فروشندگی و عرضه: تأیید دو سطحی، نسخهٔ فعال، تغییر بدون تأیید."""
from tests.conftest import auth, login


def _apply_seller(client, token, market_id, name="فروشگاه جدید"):
    r = client.post(f"/api/v1/markets/{market_id}/seller-applications", headers=auth(token),
                    json={"display_name": name,
                          "proposed_categories": ["خواربار"],
                          "delivery_methods": ["door"]})
    assert r.status_code == 200, r.text
    return r.json()


def test_seller_application_requires_membership(client, world):
    """کاربر بدون عضویت فعال نمی‌تواند درخواست فروشندگی بدهد."""
    token = login(client, "09330000200")
    client.post(f"/api/v1/markets/{world['market_id']}/membership-requests",
                headers=auth(token), json={"full_name": "بدون عضویت"})
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller-applications",
                    headers=auth(token),
                    json={"display_name": "فروشگاه", "proposed_categories": ["خواربار"]})
    assert r.status_code == 400


def test_offer_must_be_approved_to_be_public(client, world):
    """فروشنده نمی‌تواند عرضهٔ تأییدنشده را عمومی کند."""
    s_token = login(client, world["seller1_phone"])
    # محصول جدید
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/products",
                    headers=auth(s_token),
                    json={"title": "ماکارونی بسته ۵۰۰ گرمی", "category_id": world["category_id"]})
    assert r.status_code == 200
    product_id = r.json()["id"]

    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/offers", headers=auth(s_token),
                    json={"product_id": product_id, "price_rials": 400_000,
                          "supply_source": "seller_own", "initial_stock": 10,
                          "delivery_methods": ["door"]})
    assert r.status_code == 200
    offer_id = r.json()["id"]

    # هنوز پیش‌نویس است → در فروشگاه عمومی نیست
    b_token = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/offers", headers=auth(b_token))
    ids = [o["id"] for o in r.json()["items"]]
    assert offer_id not in ids

    # حتی با دانستن شناسه، جزئیات عمومی نمی‌شود
    r = client.get(f"/api/v1/markets/{world['market_id']}/offers/{offer_id}",
                   headers=auth(b_token))
    assert r.status_code == 404

    # ارسال برای تأیید و تأیید مدیر
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/offers/{offer_id}/submit",
                    headers=auth(s_token))
    assert r.status_code == 200
    a_token = login(client, world["admin_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/admin/approvals?status=pending",
                   headers=auth(a_token))
    approval = next(a for a in r.json()["items"] if a["offer"] and a["offer"]["id"] == offer_id)
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/approvals/{approval['id']}/approve",
                    headers=auth(a_token), json={})
    assert r.status_code == 200

    # حالا عمومی است
    r = client.get(f"/api/v1/markets/{world['market_id']}/offers/{offer_id}",
                   headers=auth(b_token))
    assert r.status_code == 200
    assert r.json()["status"] == "active"


def test_offer_change_requires_new_approval(client, world):
    """تغییر ماهیت (منبع تأمین) بی‌اجازه جایگزین نسخهٔ فعال نمی‌شود."""
    s_token = login(client, world["seller1_phone"])
    r = client.patch(f"/api/v1/markets/{world['market_id']}/seller/offers/{world['offer1_id']}",
                     headers=auth(s_token), json={"supply_source": "supply_chain"})
    assert r.status_code == 200

    # خریدار همچنان نسخهٔ فعال قبلی را می‌بیند
    b_token = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/offers/{world['offer1_id']}",
                   headers=auth(b_token))
    assert r.json()["supply_source"] == "seller_own"

    # رخداد تأیید در انتظار ثبت شده
    a_token = login(client, world["admin_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/admin/approvals?status=pending"
                   "&type=offer_change", headers=auth(a_token))
    assert len(r.json()["items"]) >= 1
    approval = r.json()["items"][0]
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/approvals/{approval['id']}/approve",
                    headers=auth(a_token), json={})
    assert r.status_code == 200

    # پس از تأیید، نسخهٔ جدید اعمال شده
    r = client.get(f"/api/v1/markets/{world['market_id']}/offers/{world['offer1_id']}",
                   headers=auth(b_token))
    assert r.json()["supply_source"] == "supply_chain"


def test_forbidden_category_cannot_be_used(client, world):
    a_token = login(client, world["admin_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/categories",
                    headers=auth(a_token), json={"name": "دستهٔ ممنوع", "is_allowed": False})
    assert r.status_code == 200
    cat_id = r.json()["id"]

    s_token = login(client, world["seller1_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/products",
                    headers=auth(s_token),
                    json={"title": "کالای ممنوعه", "category_id": cat_id})
    assert r.status_code == 400
