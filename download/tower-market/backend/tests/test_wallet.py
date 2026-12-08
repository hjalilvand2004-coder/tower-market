"""تست کیف پول و اعتبار خرید — شارژ (تبدیل پول به اعتبار)، پرداخت نقدی/اعتباری، بازپرداخت، کنترل مدیر.

قواعد آزموده: ایدمپوتنت بودن شارژ، موجودی هرگز منفی نمی‌شود، اعتبار فقط تا سقف،
انجماد، اصلاح دستی با دلیل و ممیزی، بازگشت وجه ابتدا به جبران اعتبار.
"""
from tests.conftest import auth, login


def _checkout_pending(client, world, key, offer_id=None):
    """سفارش در وضعیت pending_payment (بدون پرداخت) — برای آزمودن پرداخت با کیف پول."""
    oid = offer_id or world["offer3_id"]
    profile = world["profile1_id"] if oid == world["offer1_id"] else world["profile2_id"]
    token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/checkout",
                    headers={**auth(token), "Idempotency-Key": key},
                    json={"items": [{"offer_id": oid, "qty": 1}],
                          "deliveries": [{"seller_profile_id": profile,
                                          "method": "door"}]})
    assert r.status_code == 200, r.text
    return token, r.json()


def _wallet(db, world, user_id):
    from app.models import WalletAccount
    return db.query(WalletAccount).filter(
        WalletAccount.market_id == world["market_id"],
        WalletAccount.user_id == user_id).first()


def _topup(client, world, amount):
    token = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/wallet/topup",
                    headers=auth(token), json={"amount_rials": amount})
    assert r.status_code == 200, r.text
    topup_id = r.json()["id"]
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/wallet/topup/{topup_id}/verify",
                    headers={**auth(token), "Idempotency-Key": f"topup-{topup_id}"},
                    json={"simulate": "success"})
    assert r.status_code == 200, r.text
    return token, topup_id, r.json()


def test_topup_idempotent_and_min_amount(client, world):
    """شارژ کیف پول = تبدیل پول به اعتبار؛ callback تکراری هیچ اعتبار مضاعفی نمی‌سازد."""
    token = login(client, world["buyer_phone"])
    H = auth(token)

    # زیر حداقل ممنوع
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/wallet/topup",
                    headers=H, json={"amount_rials": 10_000})
    assert r.status_code == 400

    _, topup_id, res = _topup(client, world, 500_000)
    assert res["status"] == "success"
    balance1 = res["balance_rials"]
    assert balance1 >= 500_000

    # تأیید تکراری → پاسخ قبلی، بدون افزایش دوباره
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/wallet/topup/{topup_id}/verify",
                    headers=auth(token), json={"simulate": "success"})
    assert r.status_code == 200 and r.json()["status"] == "already_processed"

    r = client.get(f"/api/v1/markets/{world['market_id']}/me/wallet", headers=H)
    assert r.json()["wallet"]["balance_rials"] == balance1  # مضاعف نشد


def test_pay_order_from_wallet_balance(client, world):
    """پرداخت نقدی سفارش از موجودی کیف پول — سفارش پرداخت‌شده و تراکنش ثبت می‌شود."""
    _topup(client, world, 2_000_000)  # موجودی کافی
    token, order = _checkout_pending(client, world, "wallet-pay-1")
    total = order["total_rials"]

    r = client.post(f"/api/v1/markets/{world['market_id']}/orders/{order['id']}/pay-with-wallet",
                    headers={**auth(token), "Idempotency-Key": "walletpay-1"}, json={})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "success" and body["used_credit_rials"] == 0
    assert body["balance_rials"] >= 0

    # سفارش پرداخت‌شده؛ تلاش دوباره ممنوع
    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    assert r.json()["status"] == "paid"
    r = client.post(f"/api/v1/markets/{world['market_id']}/orders/{order['id']}/pay-with-wallet",
                    headers=auth(token), json={})
    assert r.status_code == 409


def test_credit_purchase_within_limit_and_repay(client, world):
    """خرید اعتباری: مابه‌التفاوت از سقف اعتبار؛ بازپرداخت از موجودی نقدی."""
    # صحنهٔ قطعی: موجودی ۱۰۰هزار و اعتبار مصرف‌شدهٔ صفر، مستقل از ترتیب تست‌ها
    from app.core.db import SessionLocal as _S
    _db = _S()
    try:
        _w = _wallet(_db, world, world["buyer_id"])
        _w.balance_rials = 400_000
        _w.credit_used_rials = 0
        _db.commit()
    finally:
        _db.close()

    admin = login(client, world["admin_phone"])
    buyer = login(client, world["buyer_phone"])
    # خریدار را به سطح اعتبار ۲ میلیون می‌برد (مدیر برج)
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/wallet/{world['buyer_id']}/credit-limit",
        headers=auth(admin),
        json={"limit_rials": 2_000_000, "reason": "ساکن تأییدشده با سابقهٔ خرید منظم — مصوبهٔ شورای برج"})
    assert r.status_code == 200, r.text

    # موجودی نقدی کم، سفارش بزرگ → بخش اعتباری
    token, order = _checkout_pending(client, world, "wallet-credit-1")  # عرضهٔ ۳ → ۶۰۰هزار
    total = order["total_rials"]
    r = client.post(f"/api/v1/markets/{world['market_id']}/orders/{order['id']}/pay-with-wallet",
                    headers=auth(token), json={})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["used_credit_rials"] == total - 400_000
    assert body["used_balance_rials"] == 400_000
    assert body["balance_rials"] == 0  # موجودی تمام شد، مابه‌التفاوت اعتباری شد
    credit_used = body["credit_used_rials"]
    assert credit_used == total - 400_000

    r = client.get(f"/api/v1/markets/{world['market_id']}/me/wallet", headers=auth(buyer))
    assert r.json()["wallet"]["credit_used_rials"] == credit_used

    # شارژ و بازپرداخت اعتبار
    _, _, _res = _topup(client, world, 400_000)
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/wallet/repay",
                    headers=auth(buyer), json={"amount_rials": 150_000})
    assert r.status_code == 200, r.text
    assert r.json()["credit_used_rials"] == credit_used - 150_000
    assert r.json()["balance_rials"] == 250_000


def test_credit_beyond_limit_rejected(client, world):
    """بدون سقف اعتبار کافی، خرید اعتباری رد می‌شود و هیچ تغییری ثبت نمی‌شود."""
    from app.core.db import SessionLocal
    db = SessionLocal()
    try:
        w = _wallet(db, world, world["buyer_id"])
        w.credit_limit_rials = 0
        w.balance_rials = 0
        w.credit_used_rials = 0
        db.commit()
    finally:
        db.close()

    token, order = _checkout_pending(client, world, "wallet-limit-1")
    r = client.post(f"/api/v1/markets/{world['market_id']}/orders/{order['id']}/pay-with-wallet",
                    headers=auth(token), json={})
    assert r.status_code == 409
    r = client.get(f"/api/v1/me/orders/{order['id']}", headers=auth(token))
    assert r.json()["status"] == "pending_payment"  # سفارش دست‌نخورده


def test_frozen_wallet_blocks_operations(client, world):
    """انجماد کیف پول عملیات جدید را می‌بندد اما موجودی را حفظ می‌کند."""
    admin = login(client, world["admin_phone"])
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/wallet/{world['buyer_id']}/status",
        headers=auth(admin),
        json={"status": "frozen", "reason": "رسیدگی به پروندهٔ اختلاف فعال — موقت و قابل بازبینی"})
    assert r.status_code == 200 and r.json()["status"] == "frozen"

    buyer = login(client, world["buyer_phone"])
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/wallet/topup",
                    headers=auth(buyer), json={"amount_rials": 100_000})
    assert r.status_code == 200
    tid = r.json()["id"]
    r = client.post(f"/api/v1/markets/{world['market_id']}/me/wallet/topup/{tid}/verify",
                    headers=auth(buyer), json={"simulate": "success"})
    assert r.status_code == 409  # شارژ روی کیف منجمد رد می‌شود

    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/wallet/{world['buyer_id']}/status",
        headers=auth(admin),
        json={"status": "active", "reason": "پایان رسیدگی پرونده — رفع انجماد با تصمیم مدیر"})
    assert r.status_code == 200 and r.json()["status"] == "active"


def test_admin_controls_require_reason_and_role(client, world):
    """اصلاح دستی/سقف اعتبار: دلیل الزامی، نقش مدیر الزامی، ممیزی کامل."""
    buyer = login(client, world["buyer_phone"])
    # عضو عادی نمی‌تواند کنترل مدیریتی بزند
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/wallet/{world['buyer_id']}/adjust",
        headers=auth(buyer),
        json={"amount_rials": 1_000_000, "direction": "in", "reason": "افزایش خودخواندهٔ موجودی"})
    assert r.status_code == 403

    admin = login(client, world["admin_phone"])
    # دلیل کوتاه ممنوع
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/wallet/{world['buyer_id']}/adjust",
        headers=auth(admin), json={"amount_rials": 50_000, "direction": "in", "reason": "کوتاه"})
    assert r.status_code == 400

    # اصلاح درست: افزودن با دلیل
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/wallet/{world['buyer_id']}/adjust",
        headers=auth(admin),
        json={"amount_rials": 250_000, "direction": "in",
              "reason": "جبران اشتباه ثبت‌شده در شارژ قبلی — سند تصحیح ۱۴۰۴-۰۹"})
    assert r.status_code == 200, r.text
    balance_after = r.json()["balance_rials"]

    # برداشت بیش از موجودی ممنوع
    r = client.post(
        f"/api/v1/markets/{world['market_id']}/admin/wallet/{world['buyer_id']}/adjust",
        headers=auth(admin),
        json={"amount_rials": balance_after + 9_999_999, "direction": "out",
              "reason": "برداشت بیش از موجودی که باید رد شود"})
    assert r.status_code == 409


def test_refund_returns_to_wallet_credit_first(client, world):
    """بازگشت وجه پرداخت کیف‌پولی: ابتدا جبران اعتبار مصرف‌شده، باقی به موجودی نقدی."""
    from app.core.db import SessionLocal
    from app.services import payment_service

    # تنظیم صحنه: موجودی ۲۰۰هزار، سقف ۲میلیون؛ سفارش ۶۰۰هزار → ۴۰۰هزار اعتباری
    admin = login(client, world["admin_phone"])
    client.post(f"/api/v1/markets/{world['market_id']}/admin/wallet/{world['buyer_id']}/credit-limit",
                headers=auth(admin),
                json={"limit_rials": 2_000_000, "reason": "تست بازگشت وجه اعتباری — محیط آزمون"})
    from app.core.db import SessionLocal as S
    db = S()
    try:
        w = _wallet(db, world, world["buyer_id"])
        w.balance_rials = 200_000
        w.credit_used_rials = 0
        db.commit()
    finally:
        db.close()

    token, order = _checkout_pending(client, world, "wallet-refund-1")
    r = client.post(f"/api/v1/markets/{world['market_id']}/orders/{order['id']}/pay-with-wallet",
                    headers=auth(token), json={})
    assert r.status_code == 200, r.text
    payment_id = r.json()["payment_id"]

    # بازگشت کل وجه ۶۰۰هزار: ۴۰۰هزار جبران اعتبار، ۲۰۰هزار بازگشت به موجودی
    db = S()
    try:
        from app.models import Payment
        p = db.get(Payment, payment_id)
        payment_service.create_refund(db, p, amount_rials=600_000, reason="لغو سفارش توسط فروشنده")
        db.commit()
        w = _wallet(db, world, world["buyer_id"])
        assert w.credit_used_rials == 0
        assert w.balance_rials == 200_000
    finally:
        db.close()
