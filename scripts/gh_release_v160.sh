#!/bin/bash
# انتشار ریلیز v1.6.0 بازار برج — توکن از GH_TOKEN
set -e
TOKEN="${GH_TOKEN:?set GH_TOKEN}"
REPO="hjalilvand2004-coder/tower-market"
AUTH="Authorization: token $TOKEN"
DL=/home/z/my-project/download

BODY=$(cat <<'JSON'
{
  "tag_name": "v1.6.0",
  "name": "v1.6.0 — صفحهٔ تسویهٔ حساب (/checkout) + اصلاح پرتیبل ویندوز (8074) + سند کارکردها",
  "body": "## ✨ جدید در v1.6.0\n- **صفحهٔ تسویهٔ حساب `/checkout`**: انتخاب روش تحویل به‌ازای هر فروشنده (درب واحد / لابی / دریافت از فروشنده / نماینده)، واحد و آدرس، یادداشت خریدار و پرداخت درگاه mock — رفع باگ ۴۰۴ دکمهٔ «ادامهٔ خرید و انتخاب تحویل» در سبد خرید.\n- **اصلاح پرتیبل ویندوز**: بنر ترمینال و بازشدن خودکار مرورگر روی پورت صحیح **8074** (قبلاً 8000 بود).\n- **فرانت‌اند بستهٔ لینوکس** به نسخهٔ جدید (شامل تسویهٔ حساب) به‌روزرسانی شد.\n- **۳۲ تصویر مستندات** از تمام صفحات و فرم‌ها (buyers / seller / agent / admin / super).\n\n## 📦 بسته‌ها\n| فایل | توضیح |\n|---|---|\n| `TowerMarket-Portable-Windows.zip` | نسخهٔ پرتیبل ویندوز بدون نیاز به نصب — اجرای `START-WINDOWS.bat` |\n| `TowerMarket-Portable-Linux.zip` | نسخهٔ پرتیبل لینوکس — اجرای `start.sh` |\n| `tower-market.zip` | سورس کامل (FastAPI + React) |\n| `screenshots-v1.5.zip` | تصاویر مستندات صفحات و فرم‌ها |\n\n## 🚀 اجرا\nپورت پیش‌فرض **8074** است؛ آدرس: `http://localhost:8074` — مستندات API: `http://localhost:8074/api/docs`\n\n## 🔑 حساب‌های دمو (با فعال بودن AUTO_SEED_DEMO)\nابرمدیر `09120000000` · مدیر برج `09120000001` · فروشندهٔ خرد `09120000002` · ساکن خریدار `09120000003` · نمایندهٔ تحویل `09120000005` — ورود آزمایشی یک‌کلیکی از صفحهٔ ورود."
}
JSON
)

RID=$(curl -s -H "$AUTH" -H "Content-Type: application/json" -X POST \
  https://api.github.com/repos/$REPO/releases -d "$BODY" | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "release id: $RID"

up() { curl -s -H "$AUTH" -H "Content-Type: application/zip" --data-binary @"$2" \
  "https://uploads.github.com/repos/$REPO/releases/$RID/assets?name=$3" | grep -o '"state": "[a-z]*"' | head -1; }

up "$RID" "$DL/TowerMarket-Portable-Windows.zip" "TowerMarket-Portable-Windows.zip"
up "$RID" "$DL/tower-market.zip" "tower-market.zip"
up "$RID" "$DL/screenshots-v1.5.zip" "screenshots-v1.5.zip"
up "$RID" "$DL/TowerMarket-Portable-Linux.zip" "TowerMarket-Portable-Linux.zip"
echo done
