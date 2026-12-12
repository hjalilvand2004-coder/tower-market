#!/usr/bin/env bash
# انتشار GitHub Release v1.15.0 (وضوح و اعتماد) + دارایی‌ها
set -euo pipefail
REPO="hjalilvand2004-coder/tower-market"
API="https://api.github.com/repos/${REPO}"
UPLOAD="https://uploads.github.com/repos/${REPO}/releases"
AUTH="Authorization: Bearer ${GH_TOKEN}"

cat > /home/z/my-project/scripts/v1150_release_notes.json <<'JSON'
{
  "tag_name": "v1.15.0",
  "target_commitish": "main",
  "name": "بازار برج v1.15.0 — «وضوح و اعتماد»: امروز در برج، ظرفیت واقعی فروشگاه، رسید شفاف",
  "body": "## سه اولویت بازخورد، پیاده شد\n- **«امروز در برج» — داشبورد مبتنی بر اقدام:** حداکثر ۵ کارت اقدام واقعی بالای داشبورد همهٔ نقش‌ها (آمادهٔ دریافت، نیازمند تصمیم، شارژ معوق، خرید جمعی نزدیک حد نصاب، نظرسنجی در حال بستن + کارت‌های فروشنده/اپراتور/مدیر)؛ هویت سرمه‌ای عمیق با تصویر شب برج، اقدام فیروزه‌ای، موعد کهربایی؛ هر وضعیت آیکون + برچسب متنی دارد و فقط با رنگ نشان داده نمی‌شود.\n- **قیمت نهایی و رسید شفاف:** هزینهٔ خدمت گره با نرخ درصدی بر مبنای واقعی اقلام پیش از پرداخت افشا می‌شود (قبلاً مبنای صفر بود)؛ `/checkout-options` مقایسهٔ مسیرها را می‌دهد؛ `/me/orders/{id}/receipt` رسید تفصیلی با «مسئول تحویل» هر بخش و مسیر اقدام کسری می‌سازد؛ مقایسهٔ واقعی قیمت با مقدار واحد (تومان‌بر‌کیلو)، دلایل صریح و برچسب «مقایسهٔ محدود».\n- **پایلوت فروشگاه برج با ظرفیت واقعی:** بازه‌های دریافت تاریخ‌دار با ظرفیت (مدیریت در تب «بازه‌های دریافت» پنل گره)؛ خریدار فقط بازه‌های دارای ظرفیت آزاد را می‌بیند؛ رزرو با قفل ردیف و «موعد گروه = پایان بازه»؛ پر شدن بازه = رد شفاف پیش از پرداخت؛ تعطیلی/شکست گره هرگز بی‌صدا نیست — خریدار بین «تحویل مستقیم» و «بازپرداخت همان بخش» انتخاب می‌کند؛ چهار صف عملیاتی گره: در انتظار دریافت، آمادهٔ تحویل، مانده بیش از مهلت، مغایرت.\n\n## به‌علاوه\n- **پیگیری نتیجهٔ نظرسنجی:** «مسیر تصمیم» تاریخ‌وشمار (پیشنهاد تا اقدام) + اعلان غیرفوری به رأی‌دهندگان، بدون شناسایی رأی‌دهنده.\n- **ساعات سکوت اعلان‌ها:** غیرفوری‌های ۲۲–۸ موکول به صبح؛ فوری‌ها مستثنی؛ اعلان وضعیت سفارش با عنوان امن صفحه‌قفل.\n- **سخت‌گیرسازی:** ۹۰/۹۰ آزمون سبز؛ آزمون جدید «تطبیق مالی آیدمپوتنسی» (کلید تکراری = یک اثر مالی، تطبیق دفتر کل)؛ شفاف‌سازی سندی: مدل مالی رفاهی «تعهد بدون برداشت»، رویهٔ ارتقا/بازیابی، PIN به‌عنوان عامل دوم ورود، حد انتشار آمار عمومی، جداسازی حساب‌های دمو از انتصاب ترکیبی؛ نقشهٔ راه مستند: مرسولهٔ ترکیبی، باشگاه خرید هوشمند، تابلوی فرصت‌های همکاری.\n- **مستند فنی و کارکردی v1.15.0 (PDF فارسی، ۱۰ صفحه)** پیوست همین ریلیز است — شامل بخش جدید ۴-۹ و تاریخچهٔ نسخه‌ها.\n\n## تأیید\n- build فرانت موفق (tsc + vite)؛ آزمون سرور در حالت ایزولهٔ پرتیبل: `/`، `/login`، `/intro`، تصاویر برج و آمار عمومی = ۲۰۰.\n- **۹۰/۹۰ آزمون بک‌اند سبز** (۷۹ قبلی + ۱۱ جدید: ظرفیت بازه، تصمیم خریدار، رسید، مقایسهٔ واحد، today، ساعات سکوت، تطبیق آیدمپوتنسی).\n- سند PDF با QA کامل و بازبینی بصری صفحات تأیید شد.\n\n**اجرا (پرتیبل):** استخراج کامل zip → اجرای `START-WINDOWS.bat` — بدون نصب پایتون؛ پورت پیش‌فرض 8076.\n",
  "draft": false,
  "prerelease": false
}
JSON

echo "=== ساخت/بررسی ریلیز v1.15.0 ==="
HTTP=$(curl -s -o /tmp/rel1150.json -w "%{http_code}" \
  -X POST -H "$AUTH" -H "Accept: application/vnd.github+json" \
  "${API}/releases" -d @/home/z/my-project/scripts/v1150_release_notes.json)
RELID=$(python3 -c "import json;d=json.load(open('/tmp/rel1150.json'));print(d.get('id') or '')")
if [[ "$HTTP" != "201" ]]; then
  echo "POST release → HTTP ${HTTP} — گرفتن id موجود"
  RELID=$(curl -s -H "$AUTH" "${API}/releases/tags/v1.15.0" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
fi
echo "release id: ${RELID}"

upload_asset() { # $1=file $2=name $3=content-type
  local F="$1" NAME="$2" CT="$3"
  echo ">>> ${NAME} ($(du -h "$F" | cut -f1)) ..."
  local CODE
  CODE=$(curl -s -o /tmp/up.json -w "%{http_code}" \
    -X POST -H "$AUTH" -H "Content-Type: ${CT}" \
    --data-binary @"${F}" \
    "${UPLOAD}/${RELID}/assets?name=${NAME}")
  python3 -c "import json;d=json.load(open('/tmp/up.json'));print('   HTTP ${CODE} —', d.get('name') or d.get('message'), '| state:', d.get('state'))"
}

upload_asset "/home/z/my-project/download/TowerMarket-Portable-Windows-v1.15.0.zip" "TowerMarket-Portable-Windows-v1.15.0.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market-src-v1.15.0.zip" "tower-market-src-v1.15.0.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market/docs/FEATURES.fa.md" "FEATURES.fa.md" "text/markdown"
upload_asset "/home/z/my-project/download/مستند-فنی-کارکردی-بازار-برج-v1.15.0.pdf" "TowerMarket-Technical-Functional-Document-v1.15.0.pdf" "application/pdf"

echo "=== تأیید نهایی ==="
curl -s -H "$AUTH" "${API}/releases/tags/v1.15.0" | python3 -c '
import json,sys
d=json.load(sys.stdin)
print("tag:", d.get("tag_name"), "| name:", d.get("name"))
print("url:", d.get("html_url"))
for a in d.get("assets", []): print("-", a["name"], round(a["size"]/1048576,1), "MB | state:", a["state"])
'
