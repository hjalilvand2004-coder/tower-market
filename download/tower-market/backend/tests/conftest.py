"""پیکربندی تست — دیتابیس SQLite مستقل برای هر اجرا + دادهٔ پایه."""
import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ["OTP_DEV_MODE"] = "true"
os.environ["OTP_REQUEST_LIMIT"] = "200"
os.environ["OTP_MAX_ATTEMPTS"] = "10"
os.environ["AUTO_CREATE_TABLES"] = "true"
_TEST_DIR = Path("/tmp") / f"tower_test_{uuid.uuid4().hex}"
_TEST_DIR.mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DIR}/test.db"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.models  # noqa: E402,F401


@pytest.fixture(scope="session")
def client():
    from app.core.db import Base, engine, init_db
    init_db()
    Base.metadata.create_all(engine)
    from app.main import app
    return TestClient(app)


@pytest.fixture(scope="session")
def world(client):
    """دنیای پایه: بازار، مدیر، دو فروشنده، خریدار، عرضه‌های فعال."""
    from app.core.db import SessionLocal
    from app.core.security import now_utc
    from app.models import (Category, ExternalCatalogCache, InventoryBalance, Market,
                            MarketRole, MarketRules, Membership, MembershipStatus, Offer,
                            OfferStatus, Product, ProductSource, RoleAssignment,
                            SellerPermission, SellerProfile, SellerProfileStatus,
                            SupplySource, User)

    db = SessionLocal()
    try:
        market = Market(name="برج تست", code="TEST100")
        db.add(market)
        db.flush()
        db.add(MarketRules(market_id=market.id, commission_percent=10, allow_reviews=True,
                           delivery_methods=["door", "lobby", "pickup", "agent"]))

        cat = Category(market_id=market.id, name="خواربار", is_allowed=True)
        db.add(cat)
        db.flush()

        users = {}
        for phone, name in [("09330000001", "مدیر"), ("09330000002", "فروشنده۱"),
                            ("09330000003", "خریدار"), ("09330000004", "منتظر"),
                            ("09330000005", "فروشنده۲"), ("09330000006", "خارج‌شده")]:
            u = User(phone=phone, full_name=name)
            db.add(u)
            db.flush()
            users[phone] = u

        superu = User(phone="09330000009", full_name="ابرمدیر سامانه", is_super_admin=True)
        db.add(superu)
        db.flush()
        admin = users["09330000001"]
        s1, s2 = users["09330000002"], users["09330000005"]
        buyer = users["09330000003"]
        pending_user = users["09330000004"]
        terminated_user = users["09330000006"]

        db.add(RoleAssignment(market_id=market.id, user_id=admin.id, role=MarketRole.market_admin))
        for s in (s1, s2):
            db.add(RoleAssignment(market_id=market.id, user_id=s.id, role=MarketRole.buyer))
            db.add(RoleAssignment(market_id=market.id, user_id=s.id, role=MarketRole.seller))
            db.add(Membership(market_id=market.id, user_id=s.id, status=MembershipStatus.active,
                              requested_at=now_utc()))
        db.add(Membership(market_id=market.id, user_id=buyer.id, status=MembershipStatus.active,
                          requested_at=now_utc()))
        db.add(Membership(market_id=market.id, user_id=pending_user.id,
                          status=MembershipStatus.pending, requested_at=now_utc()))
        db.add(Membership(market_id=market.id, user_id=terminated_user.id,
                          status=MembershipStatus.terminated, requested_at=now_utc()))

        profiles = {}
        for i, s in enumerate((s1, s2), start=1):
            p = SellerProfile(market_id=market.id, user_id=s.id,
                              display_name=f"فروشگاه تست {i}",
                              status=SellerProfileStatus.approved, approved_at=now_utc())
            db.add(p)
            db.flush()
            db.add(SellerPermission(seller_profile_id=p.id, category_id=cat.id))
            profiles[i] = p

        # محصول/عرضهٔ فروشندهٔ ۱ — موجودی ۵ برای تست هم‌زمانی
        p1 = Product(market_id=market.id, category_id=cat.id, title="قند ۵ کیلو",
                     source=ProductSource.local, created_by_id=s1.id)
        db.add(p1)
        db.flush()
        o1 = Offer(market_id=market.id, seller_profile_id=profiles[1].id, product_id=p1.id,
                   status=OfferStatus.active, price_rials=1_000_000, min_order_qty=1,
                   max_order_qty=5, supply_source=SupplySource.seller_own,
                   delivery_methods=["door"], delivery_fee_rials=100_000,
                   published_at=now_utc())
        db.add(o1)
        db.flush()
        db.add(InventoryBalance(offer_id=o1.id, market_id=market.id, on_hand=5, reserved=0))

        # فروشندهٔ ۲ — دو عرضه (شخصی و زنجیره‌ای)
        p2 = Product(market_id=market.id, category_id=cat.id, title="چای ۱ کیلو",
                     source=ProductSource.local, created_by_id=s2.id)
        db.add(p2)
        db.flush()
        o2 = Offer(market_id=market.id, seller_profile_id=profiles[2].id, product_id=p2.id,
                   status=OfferStatus.active, price_rials=2_000_000, min_order_qty=1,
                   supply_source=SupplySource.seller_own, delivery_methods=["door", "agent"],
                   delivery_fee_rials=200_000, published_at=now_utc())
        db.add(o2)
        db.flush()
        db.add(InventoryBalance(offer_id=o2.id, market_id=market.id, on_hand=10, reserved=0))

        p3 = Product(market_id=market.id, category_id=cat.id, title="روغن زنجیره‌ای ۳ لیتر",
                     source=ProductSource.supply_chain, external_product_id="SUP-TEST-1",
                     created_by_id=s2.id)
        db.add(p3)
        db.flush()
        o3 = Offer(market_id=market.id, seller_profile_id=profiles[2].id, product_id=p3.id,
                   status=OfferStatus.active, price_rials=500_000, min_order_qty=1,
                   supply_source=SupplySource.supply_chain, delivery_methods=["door"],
                   delivery_fee_rials=100_000, published_at=now_utc())
        db.add(o3)
        db.flush()

        db.add(ExternalCatalogCache(provider="mock", external_product_id="SUP-TEST-1",
                                    title="روغن زنجیره‌ای ۳ لیتر", category_name="خواربار",
                                    base_price_rials=450_000, available_qty=100,
                                    lead_time_hours=12, fetched_at=now_utc()))

        # یک بازار دیگر برای تست جداسازی دسترسی
        market2 = Market(name="برج دیگر", code="OTHER100")
        db.add(market2)
        db.flush()
        db.add(MarketRules(market_id=market2.id))
        db.commit()

        w = {
            "market_id": market.id, "market2_id": market2.id,
            "category_id": cat.id,
            "admin_phone": admin.phone, "admin_id": admin.id,
            "super_phone": superu.phone, "super_id": superu.id,
            "seller1_phone": s1.phone, "seller1_id": s1.id, "profile1_id": profiles[1].id,
            "seller2_phone": s2.phone, "seller2_id": s2.id, "profile2_id": profiles[2].id,
            "buyer_phone": buyer.phone, "buyer_id": buyer.id,
            "pending_phone": pending_user.phone,
            "terminated_phone": terminated_user.phone,
            "offer1_id": o1.id, "offer2_id": o2.id, "offer3_id": o3.id,
        }
        return w
    finally:
        db.close()


def login(client: TestClient, phone: str, pin: str | None = None) -> str:
    r = client.post("/api/v1/auth/otp/request", json={"phone": phone})
    assert r.status_code == 200, r.text
    code = r.json()["dev_code"]
    r = client.post("/api/v1/auth/otp/verify", json={"phone": phone, "code": code,
                                                     "admin_pin": pin})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
