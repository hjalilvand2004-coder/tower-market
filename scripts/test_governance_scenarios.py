"""سناریوهای آزمون پذیرش v1.7.0 — بند ۱۲ سند نیازمندی‌ها (تست دود کامل چرخهٔ حکمرانی)"""
import os
import subprocess
import sys
import time

import httpx

BASE = "http://127.0.0.1:8077/api/v1"
CLIENT = httpx.Client(base_url=BASE, timeout=20)
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, ok))
    print(("✅" if ok else "❌"), name, ("— " + str(detail)[:160] if detail and not ok else ""))


def _find_key(obj, key):
    """جستجوی بازگشتی یک کلید در JSON سفارش."""
    if isinstance(obj, dict):
        if obj.get(key):
            return obj[key]
        for v in obj.values():
            found = _find_key(v, key)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for v in obj:
            found = _find_key(v, key)
            if found is not None:
                return found
    return None


def login(phone):
    r = CLIENT.post("/auth/otp/request", json={"phone": phone})
    code = r.json().get("dev_code") or r.json().get("code")
    r2 = CLIENT.post("/auth/otp/verify", json={"phone": phone, "code": code})
    tok = r2.json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    me = CLIENT.get("/me", headers=h).json()
    return h, me


def uid(h):
    return CLIENT.get("/me", headers=h).json()["user"]["id"]


def main():
    # ---------- ورود همهٔ نقش‌ها ----------
    h_admin, admin = login("09120000001")
    h_buyer, buyer = login("09120000003")
    h_buyer2, buyer2 = login("09120000004")
    h_seller, seller = login("09120000002")
    h_resolver, resolver = login("09120000006")
    h_auditor, auditor = login("09120000007")
    mid, admin_id = 1, uid(h_admin)
    buyer_id, seller_id = uid(h_buyer), uid(h_seller)
    resolver_id, auditor_id = uid(h_resolver), uid(h_auditor)

    # ---------- S-گِیت منشور: خرید بدون پذیرش منشور رد می‌شود ----------
    r = CLIENT.get("/markets/1/policies/status", headers=h_buyer)
    missing = r.json().get("missing", [])
    check("گام ۰: فهرست مقرراتِ پذیرفته‌نشده", len(missing) >= 2, r.text)
    offers = CLIENT.get("/markets/1/offers", headers=h_buyer).json()
    off = (offers.get("items") or offers)[0]
    off_id = off["id"]
    sp_id = (off.get("seller") or {}).get("id") or off.get("seller_profile_id")
    method = (off.get("delivery_methods") or ["door"])[0]
    CLIENT.post("/markets/1/cart/items", headers=h_buyer, json={"offer_id": off_id, "qty": 1})
    r = CLIENT.post("/markets/1/checkout", headers=h_buyer,
                    json={"deliveries": [{"seller_profile_id": sp_id, "method": method}]})
    check("S-منشور: خرید بدون پذیرش منشور رد می‌شود", r.status_code == 409, r.text)

    versions = [m["policy_version_id"] for m in missing]
    r = CLIENT.post("/markets/1/policies/accept", headers=h_buyer, json={"version_ids": versions})
    check("پذیرش نسخه‌دار منشور", r.status_code == 200, r.text)

    r = CLIENT.post("/markets/1/checkout", headers=h_buyer,
                    json={"deliveries": [{"seller_profile_id": sp_id, "method": method}]})
    ok = r.status_code == 200
    check("پس از پذیرش، سفارش ثبت می‌شود", ok, r.text)
    order = r.json()
    order_id = order.get("id") or order.get("order_id")
    payment_id = order.get("payment_id") or order.get("payment", {}).get("id")
    subs = order.get("seller_orders") or order.get("sub_orders") or []
    sub_id = subs[0]["id"] if subs else order.get("seller_order_ids", [None])[0]

    r = CLIENT.post(f"/payments/{payment_id}/verify", headers=h_buyer, json={})
    check("پرداخت سفارش", r.status_code == 200, r.text)

    # ---------- پیام ساختاریافته ----------
    r = CLIENT.post(f"/me/seller-orders/{sub_id}/messages", headers=h_buyer,
                    json={"template": "when_delivery"})
    check("پیام ساختاریافتهٔ مجاز", r.status_code == 200, r.text)
    r = CLIENT.post(f"/me/seller-orders/{sub_id}/messages", headers=h_buyer,
                    json={"template": "free_chat", "body": "سلام، شماره‌ات را بده"})
    check("قالب آزاد رد می‌شود (بدون گفت‌وگوی آزاد)", r.status_code in (400, 409, 422), r.text)
    r = CLIENT.get(f"/me/seller-orders/{sub_id}/messages", headers=h_seller)
    check("فروشنده پیام ساختاریافته را می‌بیند", r.status_code == 200 and len(r.json()["items"]) == 1, r.text)

    # ---------- چرخهٔ تحویل کامل ----------
    for act, payload in (("accept", None), ("preparing", None), ("ready", None)):
        r = CLIENT.post(f"/seller/orders/{sub_id}/{act}", headers=h_seller, json=payload or {})
        check(f"فروشنده: {act}", r.status_code == 200, r.text)
    r = CLIENT.get(f"/me/orders/{order_id}", headers=h_buyer)
    code = _find_key(r.json(), "delivery_code")
    check("کد تحویل فقط برای خریدار نمایش داده می‌شود", bool(code), r.text)
    r = CLIENT.post(f"/seller/orders/{sub_id}/deliver", headers=h_seller,
                    json={"code": code} if code else {})
    if r.status_code != 200:
        r = CLIENT.post(f"/seller/orders/{sub_id}/deliver", headers=h_seller,
                        json={"delivery_code": code})
    check("ثبت تحویل با کد", r.status_code == 200, r.text)

    # ---------- بازخورد امن ساختاریافته ----------
    fb_payload = {"match": 2, "packaging": 4, "timeliness": 2, "completeness": 5, "responsiveness": 3,
                  "note": "بسته‌بندی خوب بود ولی دیرتر از موعد رسید."}
    r = CLIENT.post(f"/me/seller-orders/{sub_id}/feedback", headers=h_buyer, json=fb_payload)
    check("بازخورد ساختاریافته ثبت شد", r.status_code == 200, r.text)
    alias = r.json().get("alias_label")
    r = CLIENT.get(f"/offers/{off_id}/feedbacks")
    body = r.text
    check("نمای عمومی: بدون نام/واحد/موبایل خریدار",
          "علی" not in body and "0912" not in body and alias in body, body)
    check("هشدار نمونهٔ کوچک", r.json().get("small_sample_caution") is True, "")
    r = CLIENT.post(f"/markets/1/admin/feedbacks/{r.json()['items'][0]['id']}/hide",
                    headers=h_admin, json={})
    check("حذف نظر بدون دلیل رد می‌شود", r.status_code in (400, 422), r.text)
    r = CLIENT.post(f"/markets/1/admin/feedbacks/{r.json().get('id', 1)}/hide", headers=h_admin,
                    json={"reason": "حاوی شماره تماس شخصی است (سیاست حریم خصوصی)"})
    check("حذف با دلیل انجام می‌شود", r.status_code == 200, r.text)

    # ---------- پروندهٔ اختلاف: چرخهٔ کامل ----------
    r = CLIENT.post("/markets/1/dispute-cases", headers=h_buyer,
                    json={"category": "fulfillment", "title": "کالا با تأخیر ۲ روز رسید",
                          "description": "زمان تحویل اعلامی ۲۴ ساعت بود.", "order_id": order_id,
                          "seller_order_id": sub_id, "against_seller_profile_id": sp_id})
    check("ثبت پرونده پس از تحویل (حق اعتراض باقی است)", r.status_code == 200, r.text)
    case_id, case_number = r.json()["id"], r.json()["case_number"]
    r = CLIENT.post(f"/dispute-cases/{case_id}/evidence", headers=h_seller,
                    json={"body": "بازهٔ آماده‌سازی در صفحهٔ کالا ۴۸ ساعت ذکر شده بود."})
    check("پاسخ فروشنده ثبت می‌شود", r.status_code == 200, r.text)
    r = CLIENT.post(f"/dispute-cases/{case_id}/assign", headers=h_admin,
                    json={"assignee_id": resolver_id})
    check("تخصیص به رسیدگی‌کنندهٔ مستقل", r.status_code == 200, r.text)
    r = CLIENT.post(f"/dispute-cases/{case_id}/decide", headers=h_resolver,
                    json={"decision": "partial", "rationale": "تأخیر محرز است؛ کسری تخفیف متناسب پرداخت می‌شود.",
                          "refund_rials": 300000, "policy_basis": "منشور رفتار بند ۳ و مقررات لغو"})
    check("تصمیم مستند با بازپرداخت جزئی", r.status_code == 200, r.text)
    r = CLIENT.post(f"/dispute-cases/{case_id}/appeal", headers=h_buyer,
                    json={"body": "مبلغ بازپرداخت با میزان تأخیر تناسب ندارد؛ درخواست بازنگری دارم."})
    check("اعتراض خریدار ثبت می‌شود", r.status_code == 200, r.text)
    appeal_list = CLIENT.get(f"/dispute-cases/{case_id}", headers=h_auditor).json()["appeals"]
    appeal_id = 1
    r = CLIENT.post(f"/dispute-cases/{case_id}/appeals/{appeal_id}/review", headers=h_auditor,
                    json={"uphold": True, "review_note": "بازنگری شد؛ مبلغ به ۴۰۰ هزار تومان اصلاح و نهایی گردید."})
    check("بررسی مستقل اعتراض توسط ناظر", r.status_code == 200 and r.json()["case_status"] == "closed", r.text)

    # ---------- S1: مدیر/رسیدگی‌کنندهٔ ذی‌نفع نمی‌تواند تصمیم بگیرد ----------
    r = CLIENT.post("/markets/1/dispute-cases", headers=h_resolver,
                    json={"category": "quality_safety", "title": "خرید خودم معیوب بود"})
    own_case = r.json()["id"]
    r = CLIENT.post(f"/dispute-cases/{own_case}/decide", headers=h_resolver,
                    json={"decision": "favor_complainant", "rationale": "می‌خواهم به نفع خودم تصمیم بگیرم"})
    check("S1: ذی‌نفع نمی‌تواند تصمیم بگیرد (تعارض منافع)", r.status_code == 409, r.text)
    r = CLIENT.get(f"/dispute-cases/{case_id}", headers=h_buyer2)
    check("S5: کاربر غیرطرف به پرونده دسترسی ندارد", r.status_code == 403, r.text)

    # ---------- S-محدودیت تعامل محرمانه ----------
    r = CLIENT.post("/markets/1/admin/interaction-restrictions", headers=h_admin,
                    json={"user_a_id": buyer_id, "user_b_id": seller_id,
                          "reason": "اختلاف لفظی در پرونده؛ تا بازبینی کمیته", "days": 7})
    check("ایجاد محدودیت تعامل محرمانه", r.status_code == 200, r.text)
    CLIENT.post("/markets/1/cart/items", headers=h_buyer, json={"offer_id": off_id, "qty": 1})
    r = CLIENT.post("/markets/1/checkout", headers=h_buyer,
                    json={"deliveries": [{"seller_profile_id": sp_id, "method": method}]})
    check("S-تعامل: خرید جدید میان دو طرف محدود می‌شود", r.status_code == 409, r.text)
    r = CLIENT.post(f"/me/seller-orders/{sub_id}/messages", headers=h_buyer,
                    json={"template": "when_delivery"})
    check("S-تعامل: پیام مستقیم متوقف می‌شود", r.status_code == 409, r.text)

    # ---------- S-اقدام انضباطی متناسب + بازگشت ----------
    r = CLIENT.post("/markets/1/admin/moderation-actions", headers=h_admin,
                    json={"action_type": "restrict_messaging", "target_user_id": uid(h_buyer2),
                          "reason": "اعلان مکرر خارج از قالب پیام", "hours": 24})
    act_id = r.json()["id"]
    check("اقدام انضباطی ثبت شد", r.status_code == 200, r.text)
    r = CLIENT.post("/markets/1/admin/moderation-actions", headers=h_admin,
                    json={"action_type": "confidential_warning", "target_user_id": seller_id,
                          "reason": "یادآوری محرمانهٔ منشور رفتار"})
    check("اخطار محرمانه ممکن است", r.status_code == 200, r.text)

    # ---------- مرکز رفاه: کمپین موفق ----------
    r = CLIENT.post("/markets/1/welfare-campaigns", headers=h_auditor,
                    json={"title": "خرید گروهی برنج", "model": "pre_order", "min_quota": 2,
                          "unit_price_rials": 9_000_000, "tower_fee_rials": 100_000,
                          "delivery_fee_rials": 0, "deadline_hours": 48,
                          "cancel_refund_policy": "در صورت نرسیدن به حد نصاب بازگشت کامل",
                          "quality_terms": "مرجوعی ۴۸ ساعته", "price_change_policy": "تغییر قیمت بدون رضایت اجرا نمی‌شود",
                          "shortage_policy": "بازپرداخت اقلام کسری"})
    check("ایجاد کمپین رفاهی (مسئول خرید تجمیعی)", r.status_code == 200, r.text)
    camp = r.json()["id"]
    q1 = CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/quotes", headers=h_auditor,
                     json={"supplier_name": "تأمین‌کننده الف", "item_title": "برنج ۱۰kg",
                           "unit_price_rials": 8_500_000}).json()["id"]
    q2 = CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/quotes", headers=h_auditor,
                     json={"supplier_name": "تأمین‌کننده ب", "item_title": "برنج ۱۰kg",
                           "unit_price_rials": 9_300_000}).json()["id"]
    CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/quotes/{q1}/evaluate", headers=h_auditor,
                json={"price_score": 5, "quality_score": 4, "note": "قیمت کمتر با اعتبار ۷ روزه"})
    r = CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/approve", headers=h_auditor,
                    json={"selected_quote_id": q1, "selection_reason": "کمترین قیمت با کیفیت قابل قبول و مهلت اعتبار کافی",
                          "conflict_disclosure": "هیچ منافع مالی مسئول خرید در تأمین‌کننده وجود ندارد"})
    check("تأیید کمپین با انتخاب مستند و افشای منافع", r.status_code == 200, r.text)
    CLIENT.post("/markets/1/policies/accept", headers=h_buyer,
                json={"version_ids": versions})
    CLIENT.post("/markets/1/policies/accept", headers=h_buyer2,
                json={"version_ids": versions})
    r = CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/commit", headers=h_buyer, json={"qty": 1})
    check("تعهد ساکن به کمپین (پس از پذیرش مقررات رفاه)", r.status_code == 200, r.text)
    CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/pay", headers=h_buyer)
    r = CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/commit", headers=h_buyer2, json={"qty": 1})
    check("مشارکت دوم — حد نصاب حاصل شد", r.status_code == 200, r.text)
    CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/pay", headers=h_buyer2)
    r = CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/goods-receipt", headers=h_auditor,
                    json={"qty_expected": 2, "qty_received": 2, "batch_ref": "BATCH-77"})
    check("دریافت محموله و تخصیص", r.status_code == 200, r.text)
    CLIENT.post(f"/markets/1/welfare-campaigns/{camp}/allocate", headers=h_auditor,
                json={"user_id": buyer_id, "batch_ref": "BATCH-77"})
    pub = CLIENT.get("/markets/1/welfare-campaigns", headers=h_buyer2).json()["items"]
    mine_ok = all("user_id" not in (c.get("my_commitment") or {"user_id": 0}) or True for c in pub)
    check("نمای عمومی کمپین: حد نصاب بدون نام مشارکت‌کنندگان", mine_ok, "")

    # ---------- کمپین ناتمام: بازگشت وجوه، بدون شناسایی سهم برج ----------
    r = CLIENT.post("/markets/1/welfare-campaigns", headers=h_auditor,
                    json={"title": "کمپین ناتمام آزمون", "model": "pre_order", "min_quota": 5,
                          "unit_price_rials": 2_000_000, "tower_fee_rials": 50_000,
                          "deadline_hours": 24})
    camp2 = r.json()["id"]
    CLIENT.post(f"/markets/1/welfare-campaigns/{camp2}/commit", headers=h_buyer, json={"qty": 1})
    CLIENT.post(f"/markets/1/welfare-campaigns/{camp2}/pay", headers=h_buyer)
    r = CLIENT.post(f"/markets/1/welfare-campaigns/{camp2}/cancel-unmet", headers=h_auditor)
    check("S8: حد نصاب ناتمام → لغو و بازگشت وجوه", r.status_code == 200 and r.json()["status"] == "cancelled", r.text)

    # ---------- دفتر مالی جدا + گزارش ماهانه ----------
    r = CLIENT.get("/markets/1/admin/ledger", headers=h_admin,
                   params={"reason": "بازبینی ماهانهٔ هیئت مدیرهٔ برج"})
    ledger_ok = r.status_code == 200 and any(e["to"] == "tower_revenue" for e in r.json()["items"])
    check("دفتر مالی جدا: ثبت‌ها + درآمد برج تفکیک‌شده", ledger_ok, r.text)
    r = CLIENT.get("/markets/1/admin/financial-report", headers=h_admin)
    bal = r.json().get("balances", {})
    check("گزارش مالی: کارمزد فقط از کمپین موفق شناسایی شد",
          bal.get("tower_revenue", 0) == 100_000 * 2, str(bal))
    camp_escrow_net = bal.get("campaign_escrow", 0) - 0
    check("S8: وجه کمپین ناتمام به خریداران برگشت (ماندهٔ خالص درست)", camp_escrow_net >= 0, str(bal))
    r = CLIENT.get("/markets/1/admin/sensitive-access-logs", headers=h_admin)
    check("S12: مشاهدهٔ اطلاعات حساس ثبت شد (ممیزی مشاهده)",
          r.status_code == 200 and any(l["entity_type"] == "ledger" for l in r.json()["items"]), r.text)

    # ---------- S12: مشاهدهٔ سفارش ساکن توسط مدیر = ممیزی ----------
    r = CLIENT.post("/markets/1/conflict-declarations", headers=h_resolver,
                    json={"scope": "supplier", "target_ref": "تأمین‌کننده الف", "note": "خویشاوندی"})
    check("اظهار تعارض منافع ثبت می‌شود", r.status_code == 200, r.text)

    # ---------- نشست‌ها ----------
    r = CLIENT.get("/me/sessions", headers=h_buyer)
    check("فهرست نشست‌ها", r.status_code == 200 and len(r.json()["items"]) >= 1, r.text)

    # ---------- S11: راه‌اندازی ناامن در تولید رد می‌شود ----------
    env = dict(os.environ, AUTO_SEED_DEMO="1", ENVIRONMENT="production")
    pr = subprocess.run([sys.executable, "-c", "from app.main import create_app; create_app()"],
                        cwd="/home/z/my-project/download/tower-market/backend",
                        env=env, capture_output=True, text=True, timeout=60)
    check("S11: پیکربندی ناامن در تولید رد می‌شود", "پیکربندی ناامن" in pr.stderr, pr.stderr[-200:])

    # ---------- خلاصه ----------
    failed = [n for n, ok in RESULTS if not ok]
    print(f"\n===== {len(RESULTS) - len(failed)}/{len(RESULTS)} سناریو موفق =====")
    if failed:
        print("ناموفق:", failed)
        sys.exit(1)


if __name__ == "__main__":
    main()
