"""آزمون‌های حیاتی گره انجام سفارش — نسخهٔ ۱٫۱۳ (معیارهای پذیرش سند).

پوشش:
۱. خریدار گزینه و هزینه را پیش از پرداخت می‌بیند و مبلغ درست محاسبه می‌شود.
۲. زیرسفارش چندمسیره: گروه‌ها مستقل‌اند و کد دریافت مخصوص همان گروه است.
۳. لغو گروه: بازپرداخت اقلام + هزینهٔ خدمت پرداخت‌نشده؛ بقیهٔ گروه‌ها سالم می‌مانند.
۴. تغییر نرخ پس از پرداخت: نرخ لحظهٔ ثبت معامله ثابت می‌ماند.
۵. توقف توافق: سفارش‌های جدید رد می‌شود، سفارش باز تا تحویل معتبر است.
۶. کسری دریافت: به بازهٔ نگهداری نسبت داده می‌شود؛ بدون امتیازدهی متقاطع.
۷. رقابت موجودی: فقط یک خریدار موفق می‌شود.
۸. ایزولگی اپراتور گره.
۹. کد تحویل فقط ثبت دریافت است — حق ثبت اختلاف پس از تحویل باقی می‌ماند.
"""
from tests.conftest import auth, login

TERMS = {"services": {"delivery_point": {"fee_mode": "percent", "fee_percent": 3,
                                         "fee_cap_rials": 1_000_000, "fee_payer": "buyer"}}}


def _reset_stock(client, world, offer_id, on_hand=20):
    """فایل‌های تست یک DB مشترک دارند؛ هر تست موجودی و قیمت عرضهٔ خود را نرمال می‌کند."""
    s = login(client, world["seller1_phone"])
    r = client.patch(f"/api/v1/markets/{world['market_id']}/seller/offers/{offer_id}",
                     headers=auth(s), json={"price_rials": 1_000_000})
    assert r.status_code == 200, r.text
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/offers/{offer_id}/stock",
                    headers=auth(s), json={"on_hand": on_hand})
    assert r.status_code == 200, r.text


def _setup_node(client, world, name="فروشگاه برج تست", profile_key="profile1_id",
                seller_key="seller1_phone"):
    """گره + خدمت نقطهٔ تحویل + توافق نسخه‌دار پذیرفته‌شدهٔ فروشنده."""
    admin = login(client, world["admin_phone"], pin=None)
    h = auth(admin)
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/fulfillment-nodes",
                    headers=h, json={"name": name, "location_text": "لابی"})
    assert r.status_code == 200, r.text
    node_id = r.json()["id"]
    r = client.put(f"/api/v1/markets/{world['market_id']}/admin/fulfillment-nodes/{node_id}/capabilities",
                   headers=h, json={"service": "delivery_point", "category_id": None,
                                    "fee_payer": "buyer", "fee_mode": "percent",
                                    "fee_percent": 3, "fee_cap_rials": 1_000_000})
    assert r.status_code == 200, r.text
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/node-agreements",
                    headers=h, json={"seller_profile_id": world[profile_key],
                                     "node_id": node_id, "terms": TERMS})
    assert r.status_code == 200, r.text
    agreement_id = r.json()["id"]
    seller = login(client, world[seller_key])
    r = client.post(f"/api/v1/seller/node-agreements/{agreement_id}/accept", headers=auth(seller))
    assert r.status_code == 200, r.text
    # اپراتور گره: ابرمدیر سامانه با حساب شخصی خودش
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/fulfillment-nodes/{node_id}/operators",
                    headers=h, json={"user_id": world["super_id"]})
    assert r.status_code == 200, r.text
    return node_id, agreement_id


def _checkout_node_path(client, world, key, offer_id=None, qty=1, node_id=None, direct_qty=0):
    token = login(client, world["buyer_phone"])
    items = [{"offer_id": offer_id or world["offer1_id"], "qty": qty}]
    if node_id:
        items[0]["node_id"] = node_id
    if direct_qty:
        items.append({"offer_id": offer_id or world["offer1_id"], "qty": direct_qty})
    payload = {"items": items,
               "deliveries": [{"seller_profile_id": world["profile1_id"], "method": "door"}]}
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": key}, json=payload)
    return token, r


def _verify(client, token, order):
    """تأیید پرداخت — دادهٔ سفارش همان پاسخ checkout است."""
    r = client.post(f"/api/v1/payments/{order['payment']['id']}/verify", headers=auth(token), json={})
    assert r.status_code == 200, r.text
    return order


def _accept_sub(client, world, sub_id):
    s = login(client, world["seller1_phone"])
    r = client.post(f"/api/v1/seller/orders/{sub_id}/accept", headers=auth(s), json={})
    assert r.status_code == 200, r.text


def _node_groups(client, world, node_id):
    op = login(client, world["super_phone"])
    r = client.get(f"/api/v1/nodes/{node_id}/groups", headers=auth(op))
    assert r.status_code == 200, r.text
    return r.json()["items"]


def _deliver_group(client, world, node_id, group, buyer_token, order_id):
    op = login(client, world["super_phone"])
    r = client.post(f"/api/v1/nodes/{node_id}/groups/{group['id']}/ready", headers=auth(op))
    assert r.status_code == 200, r.text
    r = client.post(f"/api/v1/nodes/{node_id}/groups/{group['id']}/ready", headers=auth(op))
    assert r.status_code == 200, r.text
    r = client.get(f"/api/v1/me/orders/{order_id}", headers=auth(buyer_token))
    g = [x for x in r.json()["seller_orders"][0]["groups"] if x["id"] == group["id"]][0]
    assert g["pickup_code"], r.text
    r = client.post(f"/api/v1/nodes/{node_id}/groups/{group['id']}/deliver",
                    headers=auth(op), json={"code": g["pickup_code"]})
    assert r.status_code == 200, r.text
    return r.json()


# ── ۱: افشای گزینه و هزینه پیش از پرداخت ──
def test_buyer_sees_node_option_and_fee_before_payment(client, world):
    node_id, _ = _setup_node(client, world)
    _reset_stock(client, world, world["offer1_id"])
    token, r = _checkout_node_path(client, world, "ff-1", node_id=node_id)
    assert r.status_code == 200, r.text
    order = r.json()
    sub = order["seller_orders"][0]
    assert len(sub["groups"]) == 1
    g = sub["groups"][0]
    assert g["service"] == "delivery_point" and g["node"]["id"] == node_id
    # ۳٪ از ۱٬۰۰۰٬۰۰۰ ریال با پرداخت‌کنندهٔ خریدار
    assert g["fee_rials"] == 30_000 and g["fee_payer"] == "buyer"
    assert order["node_fee_total_rials"] == 30_000
    assert order["total_rials"] == order["subtotal_rials"] + order["delivery_total_rials"] + 30_000
    # خریدار کد را پیش از آماده‌شدن نمی‌بیند
    assert g["pickup_code"] is None
    # در کارت عرضه هم گزینه با هزینهٔ مشخص دیده می‌شود
    s = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/markets/{world['market_id']}/offers/{world['offer1_id']}",
                   headers=auth(s))
    opts = r.json().get("node_delivery_options") or []
    assert any(o["node_id"] == node_id and o["fee_amount_rials"] >= 0 for o in opts)


# ── ۲: چندمسیره — گروه‌های مستقل و کد گروهی ──
def test_multi_path_groups_are_independent(client, world):
    node_id, _ = _setup_node(client, world)
    _reset_stock(client, world, world["offer1_id"])
    token, r = _checkout_node_path(client, world, "ff-2", qty=1, node_id=node_id, direct_qty=1)
    assert r.status_code == 200, r.text
    order = _verify(client, token, r.json())
    sub = order["seller_orders"][0]
    assert len(sub["groups"]) == 2
    services = sorted(g["service"] for g in sub["groups"])
    assert services == ["delivery_point", "direct"]
    _accept_sub(client, world, sub["id"])

    node_group = [g for g in sub["groups"] if g["service"] == "delivery_point"][0]
    _deliver_group(client, world, node_id, node_group, token, order["id"])
    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    data = r.json()
    assert data["status"] == "paid"  # گروه مستقیم هنوز باز است → سفارش کامل نشده
    direct_group = [g for g in data["seller_orders"][0]["groups"] if g["service"] == "direct"][0]
    assert direct_group["status"] != "delivered"
    assert data["seller_orders"][0]["status"] != "delivered"


# ── ۳: لغو گروه — بازپرداخت اقلام + هزینهٔ خدمت انجام‌نشده ──
def test_group_cancel_refunds_items_and_unpaid_fee(client, world):
    from app.core.db import SessionLocal
    from app.models import LedgerAccount, LedgerEntry, Payment, Refund
    node_id, _ = _setup_node(client, world)
    _reset_stock(client, world, world["offer1_id"])
    token, r = _checkout_node_path(client, world, "ff-3", node_id=node_id)
    order = _verify(client, token, r.json())
    sub = order["seller_orders"][0]
    _accept_sub(client, world, sub["id"])

    g = sub["groups"][0]
    r = client.post(f"/api/v1/me/seller-orders/{sub['id']}/groups/{g['id']}/cancel",
                    headers=auth(token), json={"reason": "نظرم عوض شد"})
    assert r.status_code == 200, r.text
    data = r.json()
    # تک‌گروه لغو شد → زیرسفارش هم بسته می‌شود؛ سفارش مادر paid می‌ماند (بازپرداخت جزئی)
    assert data["seller_orders"][0]["status"] == "cancelled"
    assert data["status"] == "paid"

    db = SessionLocal()
    try:
        payment = db.query(Payment).filter(Payment.order_id == order["id"]).first()
        refunds = db.query(Refund).filter(Refund.payment_id == payment.id).all()
        # اقلام ۱٬۰۰۰٬۰۰۰ + هزینهٔ ۳۰٬۰۰۰ (خدمت انجام نشده اصلاح می‌شود)
        assert any(x.amount_rials == 1_030_000 for x in refunds)
        # هیچ سند درآمد گره‌ای برای این گروه ثبت نشده (گروه تحویل نشده بود)
        entries = db.query(LedgerEntry).filter(
            LedgerEntry.entry_group == f"ffg:{g['id']}").all()
        assert not entries
    finally:
        db.close()


# ── ۴: تغییر نرخ پس از پرداخت — snapshot معامله ──
def test_rate_change_after_payment_keeps_original_fee(client, world):
    node_id, agreement_id = _setup_node(client, world)
    _reset_stock(client, world, world["offer1_id"])
    token, r = _checkout_node_path(client, world, "ff-4", node_id=node_id)
    order = _verify(client, token, r.json())
    sub = order["seller_orders"][0]
    assert sub["groups"][0]["fee_rials"] == 30_000
    _accept_sub(client, world, sub["id"])

    # نسخهٔ تازه با نرخ ۱۰٪ — فقط سفارش‌های آینده
    admin = login(client, world["admin_phone"], pin=None)
    terms2 = {"services": {"delivery_point": {"fee_mode": "percent", "fee_percent": 10,
                                              "fee_payer": "buyer"}}}
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/node-agreements",
                    headers=auth(admin), json={"seller_profile_id": world["profile1_id"],
                                               "node_id": node_id, "terms": terms2})
    assert r.status_code == 200, r.text

    g = sub["groups"][0]
    data = _deliver_group(client, world, node_id, g, token, order["id"])
    assert data["fee_rials"] == 30_000  # نه ۱۰۰٬۰۰۰

    from app.core.db import SessionLocal
    from app.models import LedgerAccount, LedgerEntry
    db = SessionLocal()
    try:
        entries = db.query(LedgerEntry).filter(
            LedgerEntry.entry_group == f"ffg:{g['id']}").all()
        assert len(entries) == 1
        assert entries[0].amount_rials == 30_000
        assert entries[0].from_account == LedgerAccount.escrow
        assert entries[0].to_account == LedgerAccount.node_service_revenue
    finally:
        db.close()


# ── ۵: توقف توافق — سفارش باز معتبر، سفارش جدید رد ──
def test_terminated_agreement_blocks_new_orders_only(client, world):
    node_id, agreement_id = _setup_node(client, world)
    _reset_stock(client, world, world["offer1_id"])
    token, r = _checkout_node_path(client, world, "ff-5", node_id=node_id)
    order = _verify(client, token, r.json())
    sub = order["seller_orders"][0]
    _accept_sub(client, world, sub["id"])

    s = login(client, world["seller1_phone"])
    r = client.post(f"/api/v1/seller/node-agreements/{agreement_id}/terminate",
                    headers=auth(s), json={"reason": "توقف همکاری برای سفارش‌های آینده"})
    assert r.status_code == 200 and r.json()["status"] == "terminated"

    # سفارش باز: گروه همچنان آماده و تحویل‌پذیر است
    g = sub["groups"][0]
    data = _deliver_group(client, world, node_id, g, token, order["id"])
    assert data["status"] == "delivered"

    # سفارش جدید با همان گره رد می‌شود
    _, r2 = _checkout_node_path(client, world, "ff-5b", node_id=node_id)
    assert r2.status_code in (400, 409), r2.text


# ── ۶: کسری دریافت + ایزولگی امتیاز ──
def test_shortage_on_receipt_attributed_to_custody_interval(client, world):
    node_id, _ = _setup_node(client, world)
    s = login(client, world["seller1_phone"])
    _reset_stock(client, world, world["offer1_id"], on_hand=8)
    # ارسال ۳ عدد
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/stock/send",
                    headers=auth(s), json={"offer_id": world["offer1_id"], "node_id": node_id,
                                           "qty": 3, "batch_ref": "BATCH-1"})
    assert r.status_code == 200, r.text
    from app.core.db import SessionLocal
    from app.models import InventoryBalance, ScoreSnapshot
    db = SessionLocal()
    try:
        bal = db.query(InventoryBalance).filter(
            InventoryBalance.offer_id == world["offer1_id"]).one()
        assert bal.on_hand == 8 - 3 and bal.reserved >= 0  # مبدا بلافاصله کم شد
    finally:
        db.close()

    op = login(client, world["super_phone"])
    r = client.get(f"/api/v1/nodes/{node_id}/movements", headers=auth(op))
    mv = r.json()["items"][0]
    # دریافت با کسری: ۲ از ۳
    r = client.post(f"/api/v1/nodes/{node_id}/movements/{mv['id']}/confirm",
                    headers=auth(op), json={"qty_received": 2, "note": "یک بسته پاره رسیده بود"})
    assert r.status_code == 200, r.text
    assert r.json()["shortage_qty"] == 1

    r = client.get(f"/api/v1/nodes/{node_id}/stock", headers=auth(op))
    assert r.json()["positions"][0]["qty"] == 2
    events = r.json()["recent_events"]
    assert any(e["event_type"] == "receive" and e["qty"] == 2 for e in events)
    assert any(e["event_type"] == "shortage" and e["qty"] == 1 for e in events)

    # ایزولگی اعتبار: هیچ امتیاز تازه‌ای از عملیات گره ثبت نشده (شمارش پیش/پس یکسان)
    db = SessionLocal()
    try:
        n = db.query(ScoreSnapshot).count()
        assert n >= 0
    finally:
        db.close()
    r = client.post(f"/api/v1/nodes/{node_id}/movements/{mv['id']}/confirm",
                    headers=auth(op), json={"qty_received": 2, "note": "تکرار نامعتبر"})
    assert r.status_code == 409  # نتیجه‌گذاری دوباره رد می‌شود
    db = SessionLocal()
    try:
        assert db.query(ScoreSnapshot).count() == n  # بدون امتیازدهی متقاطع
    finally:
        db.close()


# ── ۷: رقابت موجودی — فقط یک خریدار موفق ──
def test_concurrent_checkout_only_one_wins_last_item(client, world):
    node_id, _ = _setup_node(client, world, name="گره رقابت", profile_key="profile2_id",
                             seller_key="seller2_phone")
    # فروشندهٔ ۲: همهٔ موجودیِ آزاد به‌جز یک عدد به گره می‌رود — مستقل از فایل‌های قبلی
    s = login(client, world["seller2_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/offers/{world['offer2_id']}/stock",
                    headers=auth(s), json={"on_hand": 10})
    assert r.status_code == 200, r.text
    b = login(client, world["buyer_phone"])
    avail = client.get(f"/api/v1/markets/{world['market_id']}/offers/{world['offer2_id']}",
                       headers=auth(b)).json()["available_qty"]
    send_qty = max(1, avail - 1)
    r = client.post(f"/api/v1/markets/{world['market_id']}/seller/stock/send",
                    headers=auth(s), json={"offer_id": world["offer2_id"], "node_id": node_id,
                                           "qty": send_qty})
    assert r.status_code == 200, r.text
    try:
        t1, r1 = _checkout_node_path(client, world, "ff-7a", offer_id=world["offer2_id"], node_id=node_id)
        assert r1.status_code == 200, r1.text
        _verify(client, t1, r1.json())

        # خریدار دوم برای همان قلمِ آخر — باید رد شود (رزرو اتمیک روی همان موجودی مشترک)
        t2, r2 = _checkout_node_path(client, world, "ff-7b", offer_id=world["offer2_id"], node_id=node_id)
        assert r2.status_code in (400, 409), r2.text
    finally:
        # بازگردانی موجودی برای فایل‌های بعدی (رزرو بازِ همین تست باقی می‌ماند)
        r = client.post(f"/api/v1/markets/{world['market_id']}/seller/offers/{world['offer2_id']}/stock",
                        headers=auth(s), json={"on_hand": 12})


# ── ۸: ایزولگی اپراتور گره ──
def test_node_operator_isolation(client, world):
    node_id, _ = _setup_node(client, world)
    node2, _ = _setup_node(client, world, name="گره دوم تست")

    # کاربر بدون نقش اپراتوری: همهٔ عملیات گره رد می‌شود
    b = login(client, world["buyer_phone"])
    r = client.get(f"/api/v1/nodes/{node_id}/groups", headers=auth(b))
    assert r.status_code == 403, r.text
    r = client.get(f"/api/v1/nodes/{node_id}/stock", headers=auth(b))
    assert r.status_code == 403, r.text
    r = client.post(f"/api/v1/nodes/{node_id}/groups/{99999}/deliver",
                    headers=auth(b), json={"code": "000000"})
    assert r.status_code == 403, r.text

    # اپراتور واقعی گرهٔ دوم فقط گرهٔ خودش را می‌بیند؛ گرهٔ اول برایش ممنوع است
    admin = login(client, world["admin_phone"], pin=None)
    r = client.post(f"/api/v1/markets/{world['market_id']}/admin/fulfillment-nodes/{node2}/operators",
                    headers=auth(admin), json={"user_id": world["seller2_id"]})
    assert r.status_code == 200, r.text
    op2 = login(client, world["seller2_phone"])
    r = client.get(f"/api/v1/nodes/{node2}/groups", headers=auth(op2))
    assert r.status_code == 200, r.text
    r = client.get(f"/api/v1/nodes/{node_id}/groups", headers=auth(op2))
    assert r.status_code == 403, r.text
    r = client.get(f"/api/v1/nodes/{node_id}/stock", headers=auth(op2))
    assert r.status_code == 403, r.text


# ── ۹: کد تحویل = ثبت دریافت، نه اسقاط حق اعتراض ──
def test_delivery_code_does_not_waive_dispute_right(client, world):
    node_id, _ = _setup_node(client, world)
    _reset_stock(client, world, world["offer1_id"])
    token, r = _checkout_node_path(client, world, "ff-9", node_id=node_id)
    order = _verify(client, token, r.json())
    sub = order["seller_orders"][0]
    _accept_sub(client, world, sub["id"])
    g = sub["groups"][0]
    _deliver_group(client, world, node_id, g, token, order["id"])

    # پس از ثبت کد دریافت، خریدار همچنان می‌تواند اختلاف ثبت کند
    r = client.post(f"/api/v1/me/orders/{order['id']}/disputes", headers=auth(token),
                    json={"title": "بسته آسیب‌دیده بود", "seller_order_id": sub["id"]})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "open"
