#!/bin/bash
# انتشار ریلیز v1.8.0 — صفحهٔ معرفی جامع، بازطراحی لاگین و ظرافت تم
set -e
TOKEN="${GH_TOKEN:?set GH_TOKEN}"
REPO="hjalilvand2004-coder/tower-market"
AUTH="Authorization: token $TOKEN"
DL=/home/z/my-project/download

BODY=$(cat <<'JSON'
{
  "tag_name": "v1.8.0",
  "name": "v1.8.0 — صفحهٔ معرفی جامع (لندینگ)، بازطراحی لاگین و ظرافت تم",
  "body": "## ✨ جدید در v1.8.0\n- **🖥 صفحهٔ معرفی جامع در ریشهٔ (`/`)** به سبک لندینگ‌های مدرن (الگوی darsyar360): هیروی گرادیانی، کارت‌های شناور پیش‌نمایش (فروشگاه، کد تحویل، پرداخت موفق، کمپین رفاهی)، **آمار زندهٔ سامانه**، شش کارت امکانات، **بخش حکمرانی v1.7** (منشور، مرکز اختلاف، تعارض منافع، حفاظت از همسایگی + بنر دفتر مالی جدا)، **تایم‌لاین مرکز رفاه و خرید تجمیعی**، پنج نقش، نحوهٔ کار، **نوار بزرگ دانلود APK**، هفت سؤال متداول و دعوت پایانی؛ هدر شیشه‌ای چسبان با لینک‌های داخلی. کاربر واردشده مستقیماً به فروشگاه می‌رود.\n- **🔐 بازطراحی صفحهٔ ورود** با رویکرد «رنگ زنده و کنتراست بالا»: تیتر گرادیانی خوش‌آمد، متن‌های فرعی پررنگ‌تر، خانه‌های OTP واضح‌تر و **دکمهٔ «نصب نسخهٔ اندروید (APK v1.8.0)»** متصل به فایل ریلیز رسمی؛ لینک بازگشت به صفحهٔ معرفی.\n- **✨ ظرافت سراسری تم**: تایپوگرافی وزیرمتن با وزن‌های دقیق‌تر (سرصفحه‌ها/دکمه‌ها)، بهبود کنتراست متن ثانویه در هر دو تم روز و شب، شعاع‌های هماهنگ کارت‌ها و دکمه‌ها، favicon گرادیانی و فرادادهٔ نمایش در موبایل؛ واکنش‌گرایی کامل تا عرض ۳۹۰ پیکسل.\n- **📱 APK اندروید v1.8.0** (versionCode 3): پوستهٔ WebView — ویژگی‌های جدید بدون به‌روزرسانی از سرور می‌آید.\n- **🔧 هم‌ترازی پورت پرتیبل روی 8076** (پیش‌فرض جدید، یکسان با سرور عمومی).\n- تمام قابلیت‌های v1.7 (حکمرانی، مرکز اختلاف، مرکز رفاه، دفتر مالی جدا، محافظ تولید) بدون تغییر حفظ شده‌اند.\n\n## 📦 بسته‌ها\n| فایل | توضیح |\n|---|---|\n| `TowerMarket-Mobile-1.8.0.apk` | اپ اندرویدی — متصل به سرور 8076 |\n| `TowerMarket-Portable-Windows.zip` | پرتیبل ویندوز — اجرا با `START-WINDOWS.bat` (پورت 8076) |\n| `TowerMarket-Portable-Linux.zip` | پرتیبل لینوکس — اجرا با `./start.sh` |\n| `tower-market-src.zip` | سورس کامل |\n| `TowerMarket-Features-Document-v1.8.0.docx` | سند رسمی کارکردها — ۲۴ فصل با تصاویر صفحهٔ معرفی و ورود جدید |\n| `FEATURES.fa.md` | خلاصهٔ متنی کارکردها |\n\n## 🚀 اجرا\nپورت پیش‌فرض پرتیبل **8076** (`http://localhost:8076`) — مستندات API: `/api/docs` — سرور عمومی: `http://188.212.96.235:8076` — ارتقا از نسخه‌های قبلی فقط با جایگزینی بسته انجام می‌شود و پایگاه دادهٔ موجود حفظ می‌ماند.\n\n## 🔑 حساب‌های دمو\nابرمدیر `09120000000` · مدیر برج `09120000001` · فروشنده `09120000002` · خریدار `09120000003` · نمایندهٔ تحویل `09120000005` · رسیدگی‌کننده/مالی `09120000006` · ناظر/خرید تجمیعی `09120000007` — ورود آزمایشی یک‌کلیکی (فقط توسعه)."
}
JSON
)

RID=$(curl -s -H "$AUTH" -H "Content-Type: application/json" -X POST \
  https://api.github.com/repos/$REPO/releases -d "$BODY" | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "release id: $RID"

up() { curl -s -H "$AUTH" -H "Content-Type: application/octet-stream" --data-binary @"$2" \
  "https://uploads.github.com/repos/$REPO/releases/$RID/assets?name=$3" | grep -o '"state": "[a-z]*"' | head -1; }

up "$RID" "$DL/TowerMarket-Mobile-1.8.0.apk" "TowerMarket-Mobile-1.8.0.apk"
up "$RID" "$DL/TowerMarket-Portable-Windows.zip" "TowerMarket-Portable-Windows.zip"
up "$RID" "$DL/TowerMarket-Portable-Linux.zip" "TowerMarket-Portable-Linux.zip"
up "$RID" "$DL/tower-market-src.zip" "tower-market-src.zip"
up "$RID" "$DL/TowerMarket-Features-Document-v1.8.0.docx" "TowerMarket-Features-Document-v1.8.0.docx"
up "$RID" "$DL/tower-market/docs/FEATURES.fa.md" "FEATURES.fa.md"
echo done
