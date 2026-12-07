#!/bin/bash
# ساخت GitHub Release v1.5.0 با آپلود assets — توکن از GH_TOKEN
set -e
TOKEN="${GH_TOKEN:?}"
REPO="hjalilvand2004-coder/tower-market"
AUTH="Authorization: token $TOKEN"
DL=/home/z/my-project/download

V150=$(curl -s -H "$AUTH" -H "Content-Type: application/json" -X POST \
  https://api.github.com/repos/$REPO/releases -d '{
  "tag_name": "v1.5.0",
  "name": "v1.5.0 — تم Aurora Premium + صفحهٔ معرفی + دستیار هوشمند + استقرار :8074",
  "body": "## 🎨 بازطراحی کامل — تم Aurora Premium\n- زبان بصری شیشه‌ای (glassmorphism) با گرادیان **بنفش→صورتی** مطابق فایل‌های aurora-theme پیوست\n- **دو تم شب و روز** با توکن‌های دقیق Aurora (شب: بنفش عمیق #1a1342→#050514؛ روز: خاکستری-آبی روشن #f8fafc→#eef2f7)\n- تایپوگرافی ظریف‌تر (وزن‌های سبک‌تر، ابعاد ریزتر، فاصله‌گذاری دقیق)\n\n## 🏠 صفحهٔ عمومی معرفی (/intro)\n- هیرو + **آمار زندهٔ سامانه** از API عمومی + ۶ ویژگی + ۴ نقش + ۴ مرحلهٔ کار + ۶ سؤال متداول + CTA و فوتر\n\n## ✨ ویجت دستیار هوشمند (پایین‌چپ، همهٔ صفحه‌ها)\n- پاسخ به پرسش‌های سامانه از پایگاه دانش + **اجرای اقدامات**: تغییر تم، ناوبری به همهٔ بخش‌ها، وضعیت سفارش‌ها، خلاصهٔ سبد، اعلان‌های خوانده‌نشده\n\n## 🚀 استقرار روی :8074\n- پورت پیش‌فرض پرتیبل‌ها 8074 شد (قابل تغییر با PORT)\n\n| فایل | توضیح |\n|---|---|\n| TowerMarket-Portable-Windows.zip | اجرای یک‌کلیکی ویندوز — START-WINDOWS.bat (پورت 8074) |\n| TowerMarket-Portable-Linux.zip | اجرای یک‌کلیکی لینوکس/مک — start.sh (پورت 8074) |\n| tower-market.zip | سورس کامل |"
}' | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "v1.5.0 release id: $V150"

up() { curl -s -H "$AUTH" -H "Content-Type: application/zip" --data-binary @"$2" \
  "https://uploads.github.com/repos/$REPO/releases/$1/assets?name=$3" | grep -o '"state": "[a-z]*"' | head -1; }

up "$V150" "$DL/TowerMarket-Portable-Windows.zip" "TowerMarket-Portable-Windows.zip"
up "$V150" "$DL/tower-market.zip" "tower-market.zip"
up "$V150" "$DL/TowerMarket-Portable-Linux.zip" "TowerMarket-Portable-Linux.zip"
echo done
