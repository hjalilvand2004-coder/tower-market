"""داشبورد خوش‌آمد نقش‌محور (/me/dashboard) — نسخهٔ ۱٫۱۴.

سناریوهای سند: آمار متناسب با نقش و کاربر، نام برج از سامانه با پیش‌فرض «برج ارکیده»،
نام نمایشی کاربر، و عدم نشت دادهٔ نقش‌های دیگر.
"""
from tests.conftest import auth, login


def test_buyer_dashboard(client, world):
    """خریدار: نام برج از بازار ثبت‌شده، بلوک سفارش‌ها، کیف پول و دونات سفارش من."""
    token = login(client, world["buyer_phone"])
    r = client.get("/api/v1/me/dashboard", headers=auth(token))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["tower"]["name"] == "برج تست"
    assert d["user"]["display_name"] == "خریدار"
    assert d["user"]["first_name"] == "خریدار"
    assert d["market_id"] == world["market_id"]
    assert "buyer" in d and d["buyer"] is not None
    assert "wallet" in d
    assert d["donut"]["kind"] == "orders"
    assert d["notifications_unread"] >= 0
    # فروشنده/مدیر/اپراتور برای خریدار صفر یا None است
    assert d["seller"] is None
    assert d["operator"] is None
    assert d["admin"] is None


def test_admin_dashboard(client, world):
    """مدیر برج: بلوک مدیریت با عضویت‌ها/تأییدها/سفارش‌ها/درآمد و دونات بازار."""
    token = login(client, world["admin_phone"])
    r = client.get("/api/v1/me/dashboard", headers=auth(token))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["admin"] is not None
    assert d["admin"]["memberships"]["active"] >= 1
    assert "approvals_pending" in d["admin"]
    assert "revenue" in d["admin"]
    assert d["donut"]["kind"] == "orders"
    assert d["donut"]["label"] == "سفارش بازار"


def test_seller_dashboard(client, world):
    """فروشنده: بلوک فروشندگی با نام فروشگاه و شمارندهٔ عرضه‌های فعال."""
    token = login(client, world["seller1_phone"])
    r = client.get("/api/v1/me/dashboard", headers=auth(token))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["seller"] is not None
    assert d["seller"]["shop_name"]
    assert d["seller"]["offers_active"] >= 1
    assert "orders_open" in d["seller"]


def test_superadmin_sees_market_without_membership(client, world):
    """ابرمدیر با market_id: برج بدون عضویت فعال هم با آمار مدیر نمایش داده می‌شود."""
    token = login(client, world["super_phone"])
    r = client.get("/api/v1/me/dashboard",
                   headers=auth(token), params={"market_id": world["market2_id"]})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["tower"]["name"] == "برج دیگر"
    assert d["admin"] is not None
    assert d["buyer"] is None  # عضو فعال نیست


def test_fallback_tower_name(client, world):
    """کاربر بدون عضویت فعال: نام برج پیش‌فرض «برج ارکیده» (درخواست کاربر)."""
    token = login(client, world["pending_phone"])
    r = client.get("/api/v1/me/dashboard", headers=auth(token))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["tower"]["name"] == "برج ارکیده"
    assert d["buyer"] is None
    assert d["admin"] is None
    assert d["wallet"] is None
