# بازار خصوصی ساکنان برج — متصل به سامانهٔ مدیریت زنجیرهٔ تأمین

پیاده‌سازی کامل MVP سند نیازمندی محصول: بازار اختصاصی هر برج با عضویت برج‌محور، نقش‌های هم‌زمان
(خریدار/فروشنده/مدیر)، تأیید دو سطحی فروشندگی و عرضه، سفارش چندفروشنده‌ای، پرداخت با idempotency،
تحویل با کد، تسویهٔ مستقل، اعلان، audit و لایهٔ یکپارچه‌سازی با زنجیرهٔ تأمین (Outbox/DLQ/webhook امضاشده).

| بخش | فناوری |
| --- | --- |
| بک‌اند | FastAPI + Pydantic v2، معماری مونولیت ماژولار |
| دیتابیس | PostgreSQL (تولید) / SQLite (توسعه و تست) — SQLAlchemy 2.0 + Alembic |
| احراز هویت | ورود با موبایل + OTP، JWT با چرخش refresh، PIN دوم برای مدیران |
| فرانت‌اند | React 18 + TypeScript + Vite + MUI v6، فارسی و RTL از ابتدا |
| تاریخ شمسی | ذخیرهٔ UTC در بک‌اند، نمایش `Intl.DateTimeFormat('fa-IR')` |
| پول | عدد صحیح **ریال** در همهٔ جا (`*_rials`)؛ نمایش تومان در UI |

## ساختار مخزن

```
tower-market/
├── backend/                 # سرویس FastAPI
│   ├── app/
│   │   ├── core/            # تنظیمات، دیتابیس، امنیت، خطاها، deps، idempotency
│   │   ├── models/          # ۲۸ جدول سند (users، markets، offers، orders، ...)
│   │   ├── services/        # منطق دامنه: OTP، عضویت، فروشنده، عرضه، موجودی،
│   │   │                    #   سبد، چک‌اوت، سفارش، پرداخت، تسویه، تحویل،
│   │   │                    #   اعلان، شکایت، گزارش، audit، یکپارچه‌سازی
│   │   ├── api/v1/          # مسیرهای REST + serializerهای پاسخ
│   │   ├── jobs/            # jobهای cron-able (انقضای سفارش، Outbox)
│   │   ├── main.py          # ساخت اپ + jobهای دوره‌ای درون‌فرآیندی
│   │   └── seed.py          # دادهٔ دمو
│   ├── alembic/             # مهاجرت اولیه (auto-generated)
│   ├── tests/               # ۳۴ تست pytest (هم‌زمانی، idempotency، دسترسی، ...)
│   └── requirements.txt
├── frontend/                # اپ React + TS (فروشگاه/پنل فروشنده/پنل مدیریت)
├── docs/
│   ├── integration-contract.md   # قرارداد اتصال به سامانه‌های زنجیرهٔ تأمین
│   └── decisions.md              # تصمیم‌های باز سند (بند ۱۵) + ماتریس پذیرش (بند ۱۳)
├── docker-compose.yml       # db + redis + api
└── Makefile
```

## راه‌اندازی سریع (توسعه — بدون داکر)

```bash
# ۱) بک‌اند
cd backend
python -m venv .venv && source .venv/bin/activate   # ویندوز: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # پیش‌فرض: SQLite + OTP_DEV_MODE=true
python -m app.seed                                  # دادهٔ دمو
uvicorn app.main:app --reload --port 8000           # http://localhost:8074/api/docs

# ۲) فرانت‌اند
cd ../frontend
npm install
npm run dev                                         # http://localhost:5173 (پروکسی به 8000)
```

**حساب‌های دمو** (ورود با OTP؛ در حالت توسعه کد در پاسخ API هم برگردانده می‌شود):

| موبایل | نقش |
| --- | --- |
| 09120000000 | ابرمدیر سامانه (PIN دوم: 123456) |
| 09120000001 | مدیر برج «نگین» |
| 09120000002 | ساکن فروشندهٔ تأییدشده (یک عرضهٔ فعال + یک پیش‌نویس از کاتالوگ زنجیره) |
| 09120000003 / 04 | ساکن خریدار |
| 09120000005 | نمایندهٔ تحویل |

کد عضویت برج برای ثبت‌نام ساکنان جدید: `NGIN100`

## ورود آزمایشی با نقش‌ها (v1.3.1)

در پایین صفحهٔ ورود، بخش **«ورود آزمایشی برای تست سامانه — با هر نقش»** قرار دارد؛ با یک کلیک
(درخواست OTP خودکار در حالت توسعه + ورود مستقیم) با هر یک از نقش‌ها وارد می‌شوید:
ابرمدیر سامانه، مدیر برج، فروشندهٔ خرد، ساکن خریدار، نمایندهٔ تحویل.
پیش‌نیاز: اجرای بک‌اند با `OTP_DEV_MODE=true` (پیش‌فرض توسعه) و دادهٔ دمو (AUTO_SEED).

## تغییرات نسخه‌ها

- **v1.5.0** — بازطراحی کامل با تم **Aurora Premium** (شیشه‌ای + گرادیان بنفش→صورتی، دو تم شب/روز، تایپوگرافی ظریف) +
  صفحهٔ عمومی معرفی سامانه در **/intro** (هیرو، آمار زنده، ویژگی‌ها، نقش‌ها، مراحل کار، سؤالات متداول) +
  **ویجت دستیار هوشمند** در پایین‌چپ همهٔ صفحه‌ها (پایگاه دانش + اجرای اقدامات: ناوبری، تغییر تم، وضعیت سفارش، سبد، اعلان‌ها) +
  پیکربندی استقرار روی پورت **8074**
- **v1.4.0** — دو تم روز (گرم و شاد) و شب با کلید تغییر در هدر + الصاق تصویر کالا در ثبت عرضه +
  لندینگ کالا: مقایسهٔ قیمت با کالاهای مشابه، نظرهای خریداران با ستاره (طیف ضعیف تا عالی) و
  امتیاز تجمیعی فروشنده + خروج از حساب در هدر و انتهای سایدبار
- **v1.3.1 — طراحی لوکس زمردی v2 (بنر گرادیانی با بافت و آمار شیشه‌ای، سطوح گلس، اسکلتون بارگذاری،
  انیمیشن ورود صفحات، متن گرادیانی) + ورود آزمایشی همهٔ نقش‌ها در صفحهٔ ورود
- **v1.3.0** — صفحهٔ مدیریت سامانهٔ ابرمدیر (ساخت برج، انتصاب مدیر، آمار، فهرست مدیران) +
  CTA فروشندهٔ خرد + محافظت مسیر `/apply` + منوی بخش‌بندی‌شده
- **v1.2.0** — رفع حلقهٔ ریدایرکت Guard + صفحهٔ ورود Aurora Glass با OTP شش‌خانه‌ای
- **v1.1.0** — نسخهٔ پرتیبل ویندوز/لینوکس + سروکردن SPA از بک‌اند + auto-seed

## اجرا با Docker Compose (PostgreSQL)

```bash
cp backend/.env.example backend/.env
docker compose up -d --build
# مهاجرت + seed به‌طور خودکار در کانتینر api اجرا می‌شود؛ Swagger: http://localhost:8074/api/docs
```

## نسخهٔ پرتیبل — بدون نیاز به نصب پایتون/PyCharm

دو بستهٔ آماده در کنار مخزن قرار می‌گیرد؛ در هر دو، فرانت‌اند ساخته‌شده از **همان سرویس بک‌اند** داده می‌شود (`http://localhost:8074`) و بار اول با دادهٔ دمو بالا می‌آید (`AUTO_SEED_DEMO=true`):

| بسته | مناسب برای | اجرا |
| --- | --- | --- |
| `TowerMarket-Portable-Windows.zip` | ویندوز ۶۴بیتی — شامل Python embeddable رسمی 3.12 + همهٔ کتابخانه‌ها | باز کردن پوشه → دابل‌کلیک `START-WINDOWS.bat` → مرورگر روی `http://localhost:8074` |
| `TowerMarket-Portable-Linux.zip` | لینوکس x86_64 — باینری یک‌فایلی PyInstaller | `chmod +x start.sh && ./start.sh` |

- دیتابیس: SQLite در پوشهٔ `data/` کنار بسته؛ هیچ نصب یا تنظیمی لازم نیست.
- ساختن دوباره از سورس: `cd backend && pyinstaller --onefile --name tower-market-server --add-data "../frontend/dist:frontend_dist" portable_server.py`
- در نسخهٔ ویندوز، پایتون داخل `python/` است و کتابخانه‌ها در `pkgs/` (از طریق `python312._pth`) — قابل بازبینی و ارتقا.

## تست‌ها

```bash
cd backend && pytest -q        # ۳۴ تست — همهٔ معیارهای پذیرش کلیدی سند را پوشش می‌دهند
```

نمونهٔ پوشش‌ها:
- `test_concurrent_checkout_never_oversells` — ۱۰ خرید هم‌زمان روی موجودی ۵ → دقیقاً ۵ موفق
- `test_verify_and_duplicate_callback` — callback تکراری، رکورد مالی تکراری نمی‌سازد
- `test_unapproved_member_cannot_see_market` / `test_market_admin_of_other_market_cannot_manage`
- `test_offer_must_be_approved_to_be_public` / `test_offer_change_requires_new_approval`
- `test_price_change_does_not_alter_old_order` — snapshot قیمت در سفارش
- `test_supply_chain_outage_is_not_fake_success` — قطعی تأمین → خطای شفاف ۵۰۳
- `test_webhook_rejects_bad_signature` / dedupe با event_id
- `test_outbox_dead_letter_after_max_retries` — صف پیام‌های ناموفق

## API

سند کامل OpenAPI در `/api/docs` (Swagger) و `/api/openapi.json` تولید می‌شود.
فهرست کلیدی مسیرها با سند نیازمندی هم‌راستاست: `auth/otp`، `membership-requests`،
`seller-applications`، `seller/offers (+submit)`، `admin/approvals (+approve/reject)`،
`cart`، `checkout`، `me/orders`، `seller/orders (+accept/ready)`، `payments/{id}/verify`،
`integrations/{provider}/webhooks` و …

## نکات تولید (خلاصه)

- `OTP_DEV_MODE=false` و `SECRET_KEY` تصادفی ۶۴+ کاراکتری الزامی است؛ مهاجرت‌ها با `alembic upgrade head`، نه `AUTO_CREATE_TABLES`.
- نگاشت نقش‌ها و بازار در **بک‌اند** کنترل می‌شود؛ به‌عنوان لایهٔ دفاعی دوم می‌توانید RLS PostgreSQL را فعال کنید (نمونهٔ policy در `docs/decisions.md`).
- درگاه پرداخت فعلی «mock» است؛ آداپتور واقعی در `payment_service` (همین نقاط create/verify/refund) جابه‌جا می‌شود و قرارداد idempotency حفظ می‌ماند.
- jobهای انقضا/Outbox درون‌فرآیندی‌اند؛ در مقیاس بالا با Celery Beat یا cron روی `python -m app.jobs.run_once all` جایگزین کنید.
- آپلود فایل‌ها دیسک محلی است؛ آداپتور S3 در `upload_service` تعویض می‌شود.
