#!/bin/bash
# ساخت GitHub Release v1.4.0 با آپلود assets — توکن از GH_TOKEN
set -e
TOKEN="${GH_TOKEN:?}"
REPO="hjalilvand2004-coder/tower-market"
AUTH="Authorization: token $TOKEN"
DL=/home/z/my-project/download

V140=$(curl -s -H "$AUTH" -H "Content-Type: application/json" -X POST \
  https://api.github.com/repos/$REPO/releases -d '{
  "tag_name": "v1.4.0",
  "name": "v1.4.0 — دو تم روز/شب + تصویر کالا + مقایسهٔ قیمت + نظر و امتیاز",
  "body": "## 🌗 دو تم روز و شب\n- تم **روز**: گرم و شاد (کرم/عسلی با لهجهٔ زمردی) — تم **شب**: سبز-ذغالی ظریف با لهجهٔ نعنایی\n- کلید تغییر با ذخیرهٔ خودکار در هدر؛ همهٔ سطوح (کارت، جدول، منو، دیالوگ، اسکرول‌بار) دوتمی\n\n## 🖼️ تصویر کالا\n- در فرم ثبت عرضه، فروشنده تا ۴ تصویر (JPG/PNG/WebP تا ۲MB) الصاق می‌کند — پیش‌نمایش و حذف\n- تصاویر در گالری لندینگ، کارت محصول و کالاهای مشابه نمایش داده می‌شود\n\n## ⚖️ مقایسهٔ قیمت در لندینگ کالا\n- نوار مقایسهٔ قیمت با ارزان‌ترین/میانگین/گران‌ترین کالاهای همان دسته + برچسب موقعیت (ارزان‌ترین، نزدیک به میانگین، گران‌تر از میانگین)\n- کارت کالاهای مشابه برای مقایسهٔ سریع\n\n## ⭐ نظر و امتیاز\n- پس از تحویل، خریدار نظر می‌دهد: ستاره (طیف ضعیف/متوسط/خوب/عالی) + متن\n- نظرات با نام نمایشی خریدار در لندینگ کالا خوانده می‌شود؛ میانگین و تعداد در همان‌جا و روی کارت‌ها\n- امتیاز تجمیعی فروشنده در لندینگ و کارت محصول + نشان «نظر شما ثبت شد» در سفارش\n\n## 🚪 خروج در دسترس\n- آیکون خروج کنار پروفایل در هدر + گزینهٔ «خروج از حساب» انتهای سایدبار\n\n| فایل | توضیح |\n|---|---|\n| TowerMarket-Portable-Windows.zip | اجرای یک‌کلیکی ویندوز (START-WINDOWS.bat) |\n| TowerMarket-Portable-Linux.zip | اجرای یک‌کلیکی لینوکس/مک (start.sh) |\n| tower-market.zip | سورس کامل |"
}' | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "v1.4.0 release id: $V140"

up() { curl -s -H "$AUTH" -H "Content-Type: application/zip" --data-binary @"$2" \
  "https://uploads.github.com/repos/$REPO/releases/$1/assets?name=$3" | grep -o '"state": "[a-z]*"' | head -1; }

up "$V140" "$DL/TowerMarket-Portable-Windows.zip" "TowerMarket-Portable-Windows.zip"
up "$V140" "$DL/tower-market.zip" "tower-market.zip"
up "$V140" "$DL/TowerMarket-Portable-Linux.zip" "TowerMarket-Portable-Linux.zip"
echo done
