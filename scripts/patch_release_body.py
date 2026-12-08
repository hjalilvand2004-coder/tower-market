"""به‌روزرسانی بدنهٔ ریلیز v1.6.0 — افزودن نسخهٔ اندروید و بستهٔ استقرار سرور"""
import json, urllib.request

import os
TOKEN = os.environ["GH_TOKEN"]
URL = "https://api.github.com/repos/hjalilvand2004-coder/tower-market/releases/472713450"

body = """## ✨ جدید در v1.6.0
- **صفحهٔ تسویهٔ حساب `/checkout`**: انتخاب روش تحویل به‌ازای هر فروشنده (درب واحد / لابی / دریافت از فروشنده / نماینده)، واحد و آدرس، یادداشت خریدار و پرداخت درگاه mock — رفع باگ ۴۰۴ دکمهٔ «ادامهٔ خرید و انتخاب تحویل» در سبد خرید.
- **📱 نسخهٔ اندروید بومی (APK)**: اپ `TowerMarket-Mobile-1.6.0.apk` (minSdk 23 / targetSdk 34، امضاشده) — متصل به سرور 188.212.96.235:8076 با صفحهٔ خطای فارسی و «تلاش دوباره».
- **🖥 بستهٔ استقرار سرور**: `TowerMarket-Deploy-188.212.96.235-8076.zip` — نصب یک‌دستوری با systemd روی پورت 8076 + راهنمای فارسی فایروال و بهره‌برداری.
- **اصلاح پرتیبل ویندوز**: بنر ترمینال و بازشدن خودکار مرورگر روی پورت صحیح **8074**.
- **سند رسمی کارکردها**: `TowerMarket-Features-Document-v1.6.0.docx` — ۱۵ فصل، ۶ جدول، ۵ تصویر.
- **۳۲ تصویر مستندات** از تمام صفحات و فرم‌ها.

## 📦 بسته‌ها
| فایل | توضیح |
|---|---|
| `TowerMarket-Mobile-1.6.0.apk` | اپ اندرویدی — نصب مستقیم (منابع ناشناس) |
| `TowerMarket-Deploy-188.212.96.235-8076.zip` | استقرار روی سرور با یک دستور (systemd، پورت 8076) |
| `TowerMarket-Portable-Windows.zip` | پرتیبل ویندوز بدون نصب — اجرای `START-WINDOWS.bat` |
| `TowerMarket-Portable-Linux.zip` | پرتیبل لینوکس — اجرای `start.sh` |
| `tower-market.zip` | سورس کامل (FastAPI + React + اپ اندروید) |
| `TowerMarket-Features-Document-v1.6.0.docx` | سند رسمی کارکردها و قابلیت‌ها |
| `screenshots-v1.5.zip` | تصاویر مستندات صفحات و فرم‌ها |

## 🚀 اجرا
- **سرور عمومی**: بستهٔ Deploy را روی سرور باز کنید و `bash INSTALL-ON-YOUR-SERVER.sh` → `http://188.212.96.235:8076` (پورت 8076/TCP در گروه امنیتی ابر باز شود).
- **پرتیبل**: پورت پیش‌فرض **8074**؛ آدرس: `http://localhost:8074` — مستندات API: `/api/docs`

## 🔑 حساب‌های دمو (AUTO_SEED_DEMO=1)
ابرمدیر `09120000000` · مدیر برج `09120000001` · فروشندهٔ خرد `09120000002` · ساکن خریدار `09120000003` · نمایندهٔ تحویل `09120000005` — ورود آزمایشی یک‌کلیکی از صفحهٔ ورود."""

req = urllib.request.Request(
    URL,
    data=json.dumps({"body": body}).encode("utf-8"),
    headers={"Authorization": f"token {TOKEN}", "Content-Type": "application/json"},
    method="PATCH",
)
with urllib.request.urlopen(req) as r:
    print("PATCH:", r.status)
