#!/bin/bash
# ساخت GitHub Releases برای v1.3.0 و v1.3.1 با آپلود assets
# توکن از متغیر محیطی GH_TOKEN خوانده می‌شود — هرگز در فایل ذخیره نشود
set -e
TOKEN="${GH_TOKEN:?GH_TOKEN تنظیم نشده است}"
REPO="hjalilvand2004-coder/tower-market"
AUTH="Authorization: token $TOKEN"
DL=/home/z/my-project/download

api() { curl -s -H "$AUTH" -H "Content-Type: application/json" "$@"; }

# ---- Release v1.3.0 (بدون asset — صرفاً برای تکمیل صفحهٔ Releases) ----
V130=$(api -X POST https://api.github.com/repos/$REPO/releases -d '{
  "tag_name": "v1.3.0",
  "name": "v1.3.0 — نقش‌های ابرمدیر و مدیر برج + جریان فروشندهٔ خرد",
  "body": "## ویژگی‌های اصلی\n- صفحهٔ مدیریت سامانه برای ابرمدیر: ساخت برج، انتصاب مدیر برج، آمار و فهرست مدیران هر برج\n- منوی بخش‌بندی‌شده بر اساس نقش‌ها + CTA «فروشندهٔ خرد شوید»\n- جریان کامل فروشندهٔ خرد: درخواست ← تأیید مدیر برج ← نقش فروشنده\n\nپکیج‌های پورتیبل در ریلیز [v1.3.1](../../releases/tag/v1.3.1) موجودند."
}' | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "v1.3.0 release id: $V130"

# ---- Release v1.3.1 با assets ----
V131=$(api -X POST https://api.github.com/repos/$REPO/releases -d '{
  "tag_name": "v1.3.1",
  "name": "v1.3.1 — طراحی لوکس زمردی v2 + ورود آزمایشی همهٔ نقش‌ها",
  "body": "## 🎨 تحول گرافیکی v2\n- بنر گرادیانی عمیق زمردی با بافت نقطه‌ای، حلقه‌های تزئینی و آمار شیشه‌ای در فروشگاه برج\n- سطوح شیشه‌ای (Glass) در کارت‌ها، نوار فیلتر و جدول‌ها + سایه‌های لایه‌ای و هاورهای نرم\n- اسکلتون بارگذاری محصولات، انیمیشن ورود صفحات، قیمت‌ها با متن گرادیانی\n- اسکرول‌بار و فوکوس‌رینگ برند‌سازی‌شده\n\n## 🧪 ورود آزمایشی با نقش‌ها\nروی صفحهٔ ورود، دکمه‌های ورود سریع برای تست با همهٔ نقش‌ها:\nابرمدیر سامانه · مدیر برج · فروشندهٔ خرد · ساکن خریدار · نمایندهٔ تحویل\n\n## 📦 فایل‌های قابل دانلود\n| فایل | توضیح |\n|---|---|\n| TowerMarket-Portable-Windows.zip | اجرای یک‌کلیکی ویندوز (run.bat) |\n| TowerMarket-Portable-Linux.zip | اجرای یک‌کلیکی لینوکس/مک (run.sh) |\n| tower-market.zip | سورس کامل (بک‌اند + فرانت + اسکریپت‌ها) |\n\nحساب‌های دمو بعد از اجرا با AUTO_SEED=1 ساخته می‌شوند؛ مدیران با PIN دوم `123456` وارد می‌شوند."
}' | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "v1.3.1 release id: $V131"

upload() {
  local id=$1 f=$2 name=$3
  echo "uploading $name ..."
  curl -s -H "$AUTH" -H "Content-Type: application/zip" \
    --data-binary @"$f" \
    "https://uploads.github.com/repos/$REPO/releases/$id/assets?name=$name" \
    | grep -o '"state": "[a-z]*"' | head -1
}

upload "$V131" "$DL/TowerMarket-Portable-Windows.zip" "TowerMarket-Portable-Windows.zip"
upload "$V131" "$DL/tower-market.zip" "tower-market.zip"
upload "$V131" "$DL/TowerMarket-Portable-Linux.zip" "TowerMarket-Portable-Linux.zip"
echo "done"
