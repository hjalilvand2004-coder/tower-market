"""آزمون‌های v1.15 «وضوح و اعتماد» — بازهٔ دریافت با ظرفیت واقعی، تصمیم خریدار،
رسید شفاف، مقایسهٔ واقعی قیمت، «امروز در برج»، ساعات سکوت و تطبیق آیدمپوتنسی."""
from datetime import timedelta

from tests.conftest import auth, login

TERMS = {"services": {"delivery_point": {"fee_mode": "fixed", "fee_amount_rials": 15_000,
                                         "fee_payer": "buyer"}}}


def _iso(dt):
    return dt.isoformat()


def _setup_node(client, world):
    admin = login(client, world["admin_phone"])
    h = auth(admin)
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/fulfillment-nodes",
                    headers=h, json={"name": "فروشگاه برج امروز", "location_text": "لابی"})
    assert r.status_code == 200, r.text
    node_id = r.json()["id"]
    r = client.put(f"/api/v1/markets/{world['market_id']}/admin/fulfillment-nodes/{node_id}/capabilities",
                   headers=h, json={"service": "delivery_point", "category_id": None,
                                    "fee_payer": "buyer", "fee_mode": "fixed",
                                    "fee_amount_rials": 15_000})
    assert r.status_code == 200, r.text
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/node-agreements",
                    headers=h, json={"seller_profile_id": world["profile1_id"],
                                     "node_id": node_id, "terms": TERMS})
    assert r.status_code == 200, r.text
    agreement_id = r.json()["id"]
    seller = login(client, world["seller1_phone"])
    r = client.post(f"/api/v1/seller/node-agreements/{agreement_id}/accept", headers=auth(seller))
    assert r.status_code == 200, r.text
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/fulfillment-nodes/{node_id}/operators",
                    headers=h, json={"user_id": world["super_id"]})
    assert r.status_code == 200, r.text
    return node_id


def _create_window(client, world, node_id, *, capacity=1, hours_ahead=2, duration_hours=2):
    from app.core.security import now_utc
    op = login(client, world["super_phone"])
    start = now_utc() + timedelta(hours=hours_ahead)
    r = client.post(f"/api/v1/nodes/{node_id}/windows", headers=auth(op),
                    json={"starts_at": _iso(start),
                          "ends_at": _iso(start + timedelta(hours=duration_hours)),
                          "capacity": capacity, "note": "بازهٔ پایلوت"})
    assert r.status_code == 200, r.text
    return r.json()


def _fresh_offer(world, *, price=1_000_000, stock=30):
    """عرضهٔ اختصاصی هر تست — DB فایل‌ها مشترک است؛ وضعیت عرضه‌های عمومی قابل اعتماد نیست."""
    from app.core.db import SessionLocal
    from app.models import (InventoryBalance, Offer, OfferStatus, Product, SupplySource)
    db = SessionLocal()
    try:
        p = Product(market_id=world["market_id"], category_id=world["category_id"],
                    title="کالای گره تست", source="local", unit_label="عدد",
                    created_by_id=world["seller1_id"])
        db.add(p)
        db.flush()
        o = Offer(market_id=world["market_id"], seller_profile_id=world["profile1_id"],
                  product_id=p.id, status=OfferStatus.active, price_rials=price,
                  min_order_qty=1, supply_source=SupplySource.seller_own,
                  delivery_methods=["door"], delivery_fee_rials=100_000,
                  published_at=now_utc_fake())
        db.add(o)
        db.flush()
        db.add(InventoryBalance(offer_id=o.id, market_id=world["market_id"],
                                on_hand=stock, reserved=0))
        db.commit()
        return o.id
    finally:
        db.close()


def now_utc_fake():
    from app.core.security import now_utc
    return now_utc()


def _checkout_node_window(client, world, node_id, window_id, key, offer_id, *, expect=200):
    token = login(client, world["buyer_phone"])
    payload = {
        "items": [{"offer_id": offer_id, "qty": 1,
                   "node_id": node_id, "window_id": window_id}],
        "deliveries": [{"seller_profile_id": world["profile1_id"], "method": "door"}],
    }
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": key}, json=payload)
    assert r.status_code == expect, r.text
    data = r.json()
    if expect == 200:
        assert data.get("seller_orders"), data
    return token, r


def _verify(client, token, order):
    r = client.post(f"/api/v1/payments/{order['payment']['id']}/verify", headers=auth(token), json={})
    assert r.status_code == 200, r.text
    return r.json()


# ────────────────────────────── بازهٔ دریافت با ظرفیت واقعی
def test_window_reservation_sets_due_and_capacity_limit(client, world):
    """وعدهٔ تحویل = پایان بازه؛ ظرفیت پر → خطای شفاف پیش از پرداخت، نه پس از آن."""
    node_id = _setup_node(client, world)
    offer_id = _fresh_offer(world)
    window = _create_window(client, world, node_id, capacity=1)

    token1, r1 = _checkout_node_window(client, world, node_id, window["id"], "win-1", offer_id)
    order1 = r1.json()
    group = order1["seller_orders"][0]["groups"][0]
    assert group["window"]["id"] == window["id"]
    assert group["due_at"] == window["ends_at"]  # موعد = پایان بازهٔ وعده‌داده‌شده
    assert group["fee_rials"] == 15_000

    # ظرفیت ۱ است؛ خریدار دوم باید با پیام روشن رد شود (Conflict)
    _checkout_node_window(client, world, node_id, window["id"], "win-2", offer_id, expect=409)

    # بازهٔ پر در گزینه‌های پیشاپرداخت هم گزینه نیست
    buyer2 = login(client, world["seller2_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/checkout-options"
                   f"?offer_id={world['offer1_id']}", headers=auth(buyer2))
    assert r.status_code == 200, r.text
    node_opt = max(r.json()["sellers"][0]["offers"][0]["node_options"],
                   key=lambda o: o["node_id"])
    assert all(w["id"] != window["id"] for w in node_opt["next_windows"])

    # لغو گروه توسط خریدار → جایگاه آزاد می‌شود و خریدار می‌تواند دوباره بخرد
    sub_id = order1["seller_orders"][0]["id"]
    r = client.post(f"/api/v1/me/seller-orders/{sub_id}/groups/{group['id']}/cancel",
                    headers=auth(token1), json={"reason": "تغییر نظر"})
    assert r.status_code == 200, r.text
    _checkout_node_window(client, world, node_id, window["id"], "win-3", offer_id)


def test_checkout_options_shows_fee_and_windows_before_payment(client, world):
    """خریدار پیش از پرداخت هزینهٔ خدمت و بازهٔ دریافت را می‌بیند (سه مسیر سند)."""
    node_id = _setup_node(client, world)
    _create_window(client, world, node_id, capacity=3)
    buyer = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/checkout-options"
                   f"?offer_id={world['offer1_id']}", headers=auth(buyer))
    assert r.status_code == 200, r.text
    seller = r.json()["sellers"][0]
    assert seller["direct"]["label"] == "تحویل مستقیم فروشنده"
    node_opt = max(seller["offers"][0]["node_options"], key=lambda o: o["node_id"])
    assert node_opt["fee_amount_rials"] == 15_000
    assert node_opt["fee_payer"] == "buyer"
    assert len(node_opt["next_windows"]) >= 1
    assert node_opt["next_windows"][0]["capacity_left"] >= 1


# ────────────────────────────── تصمیم خریدار پس از شکست/تعطیلی گره
def test_buyer_decision_refund_after_group_failure(client, world):
    """شکست گره → کارت «نیازمند تصمیم» در «امروز در برج» → بازپرداخت همان بخش."""
    node_id = _setup_node(client, world)
    offer_id = _fresh_offer(world)
    token, r = _checkout_node_window(client, world, node_id, None, "reroute-refund", offer_id)
    assert r.status_code == 200, r.text
    order = r.json()
    _verify(client, token, order)
    group = order["seller_orders"][0]["groups"][0]

    op = login(client, world["super_phone"])
    r = client.post(f"/api/v1/nodes/{node_id}/groups/{group['id']}/fail",
                    headers=auth(op), json={"reason": "تعطیلی ناگهانی فروشگاه"})
    assert r.status_code == 200, r.text

    # کارت اقدام در داشبورد خریدار
    r = client.get("/api/v1/me/dashboard", headers=auth(token))
    kinds = [a["kind"] for a in r.json()["today"]["actions"]]
    assert "needs_decision" in kinds, r.text

    sub_id = order["seller_orders"][0]["id"]
    r = client.post(f"/api/v1/me/seller-orders/{sub_id}/groups/{group['id']}/reroute",
                    headers=auth(token), json={"mode": "refund"})
    assert r.status_code == 200, r.text
    assert r.json()["amount_rials"] > 0

    # بازپرداخت واقعی ثبت شده (وضعیت پرداخت) + گروه بسته شده
    from app.core.db import SessionLocal
    from app.models import Payment, PaymentStatus, FulfillmentGroup, GroupStatus
    db = SessionLocal()
    try:
        pay = db.get(Payment, order["payment"]["id"])
        assert pay.status == PaymentStatus.partially_refunded
        g = db.get(FulfillmentGroup, group["id"])
        assert g.status == GroupStatus.cancelled
        assert g.cancel_reason and "بازپرداخت" in g.cancel_reason
    finally:
        db.close()


def test_buyer_decision_direct_after_node_deactivation(client, world):
    """تعطیلی گره با سفارش باز → خریدار «تحویل مستقیم» را انتخاب می‌کند؛ گروه مستقیم ساخته می‌شود."""
    node_id = _setup_node(client, world)
    offer_id = _fresh_offer(world)
    token, r = _checkout_node_window(client, world, node_id, None, "reroute-direct", offer_id)
    assert r.status_code == 200, r.text
    order = r.json()
    _verify(client, token, order)
    group = order["seller_orders"][0]["groups"][0]
    sub_id = order["seller_orders"][0]["id"]

    # کارت «نیازمند تصمیم» فقط بعد از تعطیلی گره ظاهر می‌شود
    r = client.get("/api/v1/me/dashboard", headers=auth(token))
    assert "needs_decision" not in [a["kind"] for a in r.json()["today"]["actions"]]
    admin = login(client, world["admin_phone"])
    r = client.patch(f"/api/v1/markets/{world['market_id']}/admin/fulfillment-nodes/{node_id}",
                     headers=auth(admin), json={"is_active": False})
    assert r.status_code == 200, r.text
    r = client.get("/api/v1/me/dashboard", headers=auth(token))
    assert "needs_decision" in [a["kind"] for a in r.json()["today"]["actions"]], r.text

    r = client.post(f"/api/v1/me/seller-orders/{sub_id}/groups/{group['id']}/reroute",
                    headers=auth(token), json={"mode": "direct"})
    assert r.status_code == 200, r.text

    from app.core.db import SessionLocal
    from app.models import FulfillmentGroup, GroupStatus
    db = SessionLocal()
    try:
        old = db.get(FulfillmentGroup, group["id"])
        assert old.status == GroupStatus.cancelled
        new_groups = db.query(FulfillmentGroup).filter(
            FulfillmentGroup.seller_order_id == sub_id).all()
        assert any(g.service == "direct" and g.status == GroupStatus.pending
                   for g in new_groups)
        # اقلام به گروه مستقیم منتقل شده‌اند
        assert not db.query(FulfillmentGroup).filter(
            FulfillmentGroup.id == group["id"],
            FulfillmentGroup.fee_rials > 0).filter(
            FulfillmentGroup.status == GroupStatus.pending).first()
    finally:
        db.close()


# ────────────────────────────── رسید شفاف
def test_order_receipt_breakdown_and_responsible(client, world):
    """رسید: اجزای مبلغ نهایی + مسئول تحویل هر بخش، بدون تماس با مدیر."""
    node_id = _setup_node(client, world)
    offer_id = _fresh_offer(world)
    token, r = _checkout_node_window(client, world, node_id, None, "receipt-1", offer_id)
    order = r.json()
    _verify(client, token, order)
    r = client.get(f"/api/v1/me/orders/{order['id']}/receipt", headers=auth(token))
    assert r.status_code == 200, r.text
    rec = r.json()
    assert rec["subtotal_rials"] == 1_000_000
    assert rec["node_fee_total_rials"] == 15_000
    assert rec["total_rials"] == (rec["subtotal_rials"] + rec["delivery_total_rials"]
                                  + rec["node_fee_total_rials"])
    sub = rec["seller_orders"][0]
    assert sub["seller_name"] == "فروشگاه تست 1"
    grp = sub["groups"][0]
    assert grp["responsible"] == "فروشگاه برج"
    assert grp["fee_note"] == "هزینهٔ خدمت فروشگاه برج"
    assert grp["items"][0]["title"]
    assert rec["guidance"]["route"] == "/disputes"


# ────────────────────────────── مقایسهٔ واقعی قیمت
def _make_offer_with_unit(client_unused, world, *, price, unit_qty, fee=0):
    """عرضهٔ هم‌دسته با مقدار عددی واحد — مستقل از وضعیت عرضه‌های دیگر تست‌ها."""
    from app.core.db import SessionLocal
    from app.models import (InventoryBalance, Offer, OfferStatus, Product, SupplySource)
    db = SessionLocal()
    try:
        p = Product(market_id=world["market_id"], category_id=world["category_id"],
                    title="برنج تست", brand="برند تست", source="local",
                    unit_label="بسته", created_by_id=world["seller1_id"])
        db.add(p)
        db.flush()
        o = Offer(market_id=world["market_id"], seller_profile_id=world["profile1_id"],
                  product_id=p.id, status=OfferStatus.active, price_rials=price,
                  unit_qty=unit_qty, min_order_qty=1, supply_source=SupplySource.seller_own,
                  delivery_methods=["door"], delivery_fee_rials=fee,
                  published_at=now_utc_fake())
        db.add(o)
        db.flush()
        db.add(InventoryBalance(offer_id=o.id, market_id=world["market_id"],
                                on_hand=10, reserved=0))
        db.commit()
        return o.id
    finally:
        db.close()


def now_utc_fake():
    from app.core.security import now_utc
    return now_utc()


def test_real_price_comparison_unit_based(client, world):
    """قیمت واحد (تومان بر کیلو) مبنای مقایسه است؛ دلایل صریح و بدون دادهٔ گمراه‌کننده."""
    cheap = _make_offer_with_unit(client, world, price=150_000, unit_qty=1.0, fee=0)
    subject_id = _make_offer_with_unit(client, world, price=1_000_000, unit_qty=5.0, fee=100_000)

    buyer = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/offers/{subject_id}/compare",
                   headers=auth(buyer))
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["comparable_count"] >= 2
    assert data["limited"] is False
    prices = [i["unit_price_rials"] for i in data["items"] if i["unit_price_rials"]]
    assert prices == sorted(prices)  # مرتب بر اساس قیمت واحد
    subject = next(i for i in data["items"] if i["is_subject"])
    assert subject["unit_price_rials"] == 200_000  # ۱٬۰۰۰٬۰۰۰ / ۵ کیلو
    cheap_row = next(i for i in data["items"] if i["offer_id"] == cheap)
    assert cheap_row["unit_price_rials"] == 150_000
    assert "قیمت واحد کمتر" in cheap_row["reasons"]
    assert "بدون هزینهٔ ارسال" in cheap_row["reasons"]


def test_comparison_limited_without_unit_data(client, world):
    """بدون مقدار عددی واحد → برچسب «مقایسهٔ محدود»، نه رتبه‌بندی گمراه‌کننده.

    دستهٔ تازه و عرضهٔ بدون unit_qty — بدون وابستگی به عرضه‌های تست‌های دیگر.
    """
    from app.core.db import SessionLocal
    from app.models import Category, InventoryBalance, Offer, OfferStatus, Product, SupplySource
    db = SessionLocal()
    try:
        cat = Category(market_id=world["market_id"], name="لوازم خانگی تست",
                       is_allowed=True)
        db.add(cat)
        db.flush()
        p = Product(market_id=world["market_id"], category_id=cat.id,
                    title="اتو بخار تست", source="local", unit_label="عدد",
                    created_by_id=world["seller1_id"])
        db.add(p)
        db.flush()
        o = Offer(market_id=world["market_id"], seller_profile_id=world["profile1_id"],
                  product_id=p.id, status=OfferStatus.active, price_rials=800_000,
                  min_order_qty=1, supply_source=SupplySource.seller_own,
                  delivery_methods=["door"], published_at=now_utc_fake())
        db.add(o)
        db.flush()
        db.add(InventoryBalance(offer_id=o.id, market_id=world["market_id"],
                                on_hand=5, reserved=0))
        db.commit()
        offer_id = o.id
    finally:
        db.close()
    buyer = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/offers/{offer_id}/compare",
                   headers=auth(buyer))
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["comparable_count"] < 2
    assert data["limited"] is True
    assert data["limited_note"]


# ────────────────────────────── «امروز در برج»
def test_today_cards_for_seller_and_admin(client, world):
    """سفارش در انتظار پذیرش برای فروشنده و تأییدهای در انتظار برای مدیر."""
    s_token = login(client, world["seller1_phone"])
    buyer = login(client, world["buyer_phone"])
    offer_id = _fresh_offer(world)
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(buyer), "Idempotency-Key": "today-1"},
                    json={"items": [{"offer_id": offer_id, "qty": 1}],
                          "deliveries": [{"seller_profile_id": world["profile1_id"],
                                          "method": "door"}]})
    assert r.status_code == 200, r.text
    r = client.get("/api/v1/me/dashboard", headers=auth(s_token))
    today = r.json()["today"]
    kinds = [a["kind"] for a in today["actions"]]
    assert "seller_orders" in kinds, today
    card = next(a for a in today["actions"] if a["kind"] == "seller_orders")
    assert card["urgency"] == "urgent" and card["count"] >= 1
    assert card["message"] and card["route"] == "/seller-orders"

    # عرضهٔ جدید در انتظار تأیید → کارت مدیر
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/products",
                    headers=auth(s_token), json={"title": "نان محلی", "category_id": world["category_id"]})
    assert r.status_code == 200, r.text
    pid = r.json()["id"]
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/offers",
                    headers=auth(s_token),
                    json={"product_id": pid, "price_rials": 300_000, "initial_stock": 4,
                          "supply_source": "seller_own", "delivery_methods": ["door"]})
    assert r.status_code == 200, r.text
    offer_id = r.json()["id"]
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/offers/{offer_id}/submit",
                    headers=auth(s_token))
    assert r.status_code == 200, r.text
    admin = login(client, world["admin_phone"])
    r = client.get("/api/v1/me/dashboard", headers=auth(admin))
    kinds = [a["kind"] for a in r.json()["today"]["actions"]]
    assert "admin_approvals" in kinds, r.text


def test_today_pickup_ready_card(client, world):
    """گروه آماده → کارت «آمادهٔ دریافت» با موعد و مسیر سفارش."""
    node_id = _setup_node(client, world)
    offer_id = _fresh_offer(world)
    token, r = _checkout_node_window(client, world, node_id, None, "today-ready", offer_id)
    order = r.json()
    _verify(client, token, order)
    group = order["seller_orders"][0]["groups"][0]
    s = login(client, world["seller1_phone"])
    r = client.post(f"/api/v1/seller/orders/{order['seller_orders'][0]['id']}/accept",
                    headers=auth(s), json={})
    assert r.status_code == 200, r.text
    op = login(client, world["super_phone"])
    r = client.post(f"/api/v1/nodes/{node_id}/groups/{group['id']}/ready", headers=auth(op))
    assert r.status_code == 200, r.text
    r = client.post(f"/api/v1/nodes/{node_id}/groups/{group['id']}/ready", headers=auth(op))
    assert r.status_code == 200, r.text

    r = client.get("/api/v1/me/dashboard", headers=auth(token))
    actions = r.json()["today"]["actions"]
    card = next((a for a in actions if a["kind"] == "pickup_ready"), None)
    assert card is not None, r.text
    assert card["urgency"] in ("action", "urgent")
    assert card["route"].startswith("/orders/")
    assert card["deadline_at"] is not None

    # صف «آماده تحویل» اپراتور هم پر شده است
    r = client.get(f"/api/v1/nodes/{node_id}/queues", headers=auth(op))
    assert r.status_code == 200, r.text
    q = r.json()
    assert len(q["ready_for_handover"]) >= 1
    assert q["ready_for_handover"][0]["first_item_title"]
    assert "window" in q["ready_for_handover"][0]


# ────────────────────────────── ساعات سکوت اعلان‌ها
def test_quiet_hours_deferral_logic(client, world):
    """اعلان غیرفوریِ شب تا ۸ صبح موکول می‌شود؛ فوری‌ها و روزها بلافاصله."""
    from datetime import datetime, timezone
    from app.services.notification_service import deliver_at_for, QUIET_END_HOUR

    night = datetime(2026, 12, 12, 23, 30, tzinfo=timezone.utc)
    assert deliver_at_for(night, "survey.followup") is not None
    assert deliver_at_for(night, "order.created") is None           # فوری
    assert deliver_at_for(night, "fulfillment.delivered") is None   # فوری
    noon = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
    assert deliver_at_for(noon, "survey.followup") is None
    deferred = deliver_at_for(night, "survey.followup")
    assert deferred.hour == QUIET_END_HOUR and deferred > night

    # ردیف موکول‌شده در فهرست اعلان‌ها و شمار نخوانده‌ها دیده نمی‌شود تا موعد
    from app.core.db import SessionLocal
    from app.models import Notification
    db = SessionLocal()
    try:
        buyer_id = world["buyer_id"]
        db.add(Notification(user_id=buyer_id, type="survey.followup", title="اعلان شبانه",
                            deliver_after=deferred))
        hidden = Notification(user_id=buyer_id, type="order.created", title="سفارش ثبت شد")
        db.add(hidden)
        db.commit()
    finally:
        db.close()
    token = login(client, world["buyer_phone"])
    r = client.get("/api/v1/me/notifications", headers=auth(token))
    titles = [n["title"] for n in r.json()["items"]]
    assert "اعلان شبانه" not in titles
    assert "سفارش ثبت شد" in titles


# ────────────────────────────── تطبیق مالی آیدمپوتنسی
def test_idempotent_checkout_no_double_financial_effect(client, world):
    """چک‌اوت با کلید تکراری → یک سفارش؛ پرداخت تکراری → اثر مالی یک‌بار؛ تطبیق دفتر کل."""
    offer_id = _fresh_offer(world)
    buyer = login(client, world["buyer_phone"])
    key = "idem-recon-1"
    payload = {"items": [{"offer_id": offer_id, "qty": 1}],
               "deliveries": [{"seller_profile_id": world["profile1_id"], "method": "door"}]}
    r1 = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                     headers={**auth(buyer), "Idempotency-Key": key}, json=payload)
    r2 = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                     headers={**auth(buyer), "Idempotency-Key": key}, json=payload)
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]  # یک سفارش، نه دو

    order = r1.json()
    pay_id = order["payment"]["id"]
    p1 = client.post(f"/api/v1/payments/{pay_id}/verify", headers=auth(buyer), json={})
    p2 = client.post(f"/api/v1/payments/{pay_id}/verify", headers=auth(buyer), json={})
    assert p1.json()["status"] == "success"
    assert p2.json()["status"] == "already_processed"

    from app.core.db import SessionLocal
    from app.models import LedgerEntry, Order, OrderStatus, Payment, PaymentStatus
    db = SessionLocal()
    try:
        orders = db.query(Order).filter(Order.buyer_id == world["buyer_id"],
                                        Order.order_number == order["order_number"]).all()
        assert len(orders) == 1
        pay = db.get(Payment, pay_id)
        assert pay.status == PaymentStatus.success
        # تطبیق: اسناد امانیِ این سفارش مجموعاً یک‌بار مبلغ سفارش را ثبت کرده‌اند
        escrow_entries = db.query(LedgerEntry).filter(
            LedgerEntry.entry_group == f"order:{order['order_number']}").all()
        total_posted = sum(e.amount_rials for e in escrow_entries
                           if e.from_account == "buyer_funds")
        assert total_posted == order["total_rials"], \
            (total_posted, order["total_rials"], len(escrow_entries))
        assert orders[0].status == OrderStatus.paid
    finally:
        db.close()
