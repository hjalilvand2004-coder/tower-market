# قرارداد یکپارچه‌سازی با سامانه‌های زنجیرهٔ تأمین (پیشنهادی v1)

سامانهٔ بازار، «مرجع اصلی داده» برای برج/عضویت/عرضه/سفارش است و برای کاتالوگ، موجودی
تأمین‌کننده و عملیات انبار فقط با سامانهٔ خارجی هم‌گام می‌شود. این سند قرارداد REST
پیشنهادی برای هر تأمین‌کننده است؛ آداپتور مرجع آن در بک‌اند پیاده شده و کافی است
سامانهٔ موجود شما این endpointها را ارائه کند.

## اصل‌ها

1. **شناسهٔ دوگانه**: هر موجودیت با `external_mappings` نگهداری می‌شود
   (`(provider, entity_type, internal_id)` ↔ `external_id`). سامانهٔ بازار هیچ‌وقت شناسهٔ
   بیرونی را به‌عنوان کلید داخلی استفاده نمی‌کند.
2. **Idempotency**: همهٔ عملیات تکرارپذیر (reserve/release/supply-request) کلید
   `idempotency_key` می‌گیرند؛ تکرار همان کلید = همان نتیجه، بدون اثر جانبی دوم.
3. **بدون موفقیت کاذب**: خطای شبکه/timeout → پاسخ `503` به کاربر و ثبت رخداد؛ هیچ مسیری
   نتیجهٔ تأمین را حدس نمی‌زند. اگر سامانهٔ شما رزرو قطعی ندارد، مدل «تأیید تأمین/پیش‌سفارش»
   فعال است و وعدهٔ موجودی قطعی داده نمی‌شود.
4. **صف و retry**: پیام‌های خروجی در `integration_events` (Outbox) با backoff نمایی
   (۳۰×۲ⁿ ثانیه، حداکثر ۵ تلاش) ارسال می‌شوند؛ پس از آن به DLQ (`status=dead`) می‌روند و
   در گزارش مغایرت قابل مشاهده‌اند.
5. **احراز هویت**: فراخوانی‌های بازار با `Authorization: Bearer <API Key>`؛ webhookهای
   سامانهٔ شما با امضای HMAC-SHA256 (هدر `X-Signature`) با Secret اختصاصی provider.

## API سامانهٔ تأمین‌کننده (که بازار فراخوانی می‌کند)

| متد | مسیر | بدنه/خروجی |
| --- | --- | --- |
| GET | `/api/v1/catalog` | `{items: [{external_product_id, title, category, unit, base_price_rials, available_qty, lead_time_hours, payload}]}` |
| GET | `/api/v1/stock/{external_product_id}` | `{available_qty, lead_time_hours, base_price_rials}` |
| POST | `/api/v1/stock/reserve` | `{external_product_id, qty, idempotency_key}` → `{reservation_ref}` (کمبود موجودی = خطای ۴xx با کد `insufficient_stock`) |
| POST | `/api/v1/stock/release` | `{reservation_ref}` → 204 |
| POST | `/api/v1/supply-requests` | `{external_product_id, qty, internal_ref, idempotency_key}` → `{supply_ref}` |
| GET | `/api/v1/supply-requests/{supply_ref}` | `{status: pending\|confirmed\|shipped\|delivered\|failed}` |
| POST | `/api/v1/events` | دریافت رخدادهای Outbox بازار (اختیاری) |

واحد مبالغ: **ریال (عدد صحیح)** — همان قرارداد داخلی بازار.

## Webhook سامانهٔ تأمین‌کننده → بازار

```
POST /api/v1/integrations/{provider}/webhooks
Headers: X-Signature: hex(HMAC-SHA256(raw_body, webhook_secret))
Body: {"event_id": "uuid-یکتا", "type": "...", "data": {...}}
```

- `event_id` تکراری → پاسخ `{"status": "duplicate"}` بدون اثر جانبی (dedupe با UniqueConstraint).
- انواع پشتیبانی‌شده در v1:
  - `stock.updated` → `{external_product_id, available_qty}` (بروزرسانی کش موجودی)
  - `supply.confirmed` → `{ref}` (شناسهٔ supply_ref؛ قلم سفارش → `supplied`)
  - `supply.failed` → `{ref}` (قلم → `failed` + اعلان فروشنده؛ موفقیت کاذب نداریم)

## جریان سفارشِ تأمین‌شده از زنجیره

```
چک‌اوت → reserve(external_product_id, qty, idem)      # شکست = توقف کل سفارش
پذیرش فروشنده → create_supply_request(...)            # شکست = قلم failed + هشدار (نه تأیید کاذب)
وبهوک supply.confirmed → قلم supplied
لغو/انقضا/رد → release(reservation_ref)
```

## مغایرت و تطبیق دوره‌ای

`GET /api/v1/admin/integration/reconciliation` (ابرمدیر) گزارش می‌دهد:
نگاشت‌ها به تفکیک موجودیت، وضعیت رخدادها، رخدادهای DLQ و کش موجودی کالاهای زنجیره‌ای
با زمان آخرین هم‌گام‌سازی. توصیه: اجرای روزانه + تطبیق هفتگی با گزارش انبار سامانهٔ موجود.

## سیم‌کشی به سامانهٔ واقعی شما

1. ابرمدیر در `/super-integrations` پیکربندی `Base URL / API Key / Webhook Secret` را ثبت می‌کند.
2. `provider=http` را فعال کنید (`SUPPLY_PROVIDER=http` یا از UI)؛ آداپتور `GenericHttpProvider`
   در `backend/app/services/integration_service.py` دقیقاً همین قرارداد را صدا می‌زند.
3. اگر نام مسیرهای سامانهٔ شما متفاوت است، فقط همان کلاس را ویرایش کنید؛ بقیهٔ سامانه بی‌تغییر می‌ماند.
4. برای تست قطعی/خطا، کالایی با شناسهٔ پیشوند `UNREACHABLE` در کاتالوگ mock همیشه خطا می‌دهد.
