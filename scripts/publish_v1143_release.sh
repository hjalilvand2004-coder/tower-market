#!/usr/bin/env bash
# انتشار GitHub Release v1.14.3 (بازطراحی لندینگ/ورود + مستند فنی PDF) + دارایی‌ها
set -euo pipefail
REPO="hjalilvand2004-coder/tower-market"
API="https://api.github.com/repos/${REPO}"
UPLOAD="https://uploads.github.com/repos/${REPO}/releases"
AUTH="Authorization: Bearer ${GH_TOKEN}"

cat > /home/z/my-project/scripts/v1143_release_notes.json <<'JSON'
{
  "tag_name": "v1.14.3",
  "target_commitish": "main",
  "name": "بازار برج v1.14.3 — بازطراحی رویایی لندینگ و صفحهٔ ورود + مستند فنی و کارکردی",
  "body": "## تازه‌ها\n- **بازطراحی کامل صفحهٔ لاگین:** آرورای لایه‌لایهٔ پررنگ (بنفش، سرخابی، نیلی، فیروزه‌ای)، حلقهٔ مخروطی چرخان، ستاره‌های چشمک‌زن، کارت شیشه‌ای درخشان و متن‌های کاملاً روشن و پرکنتراست — همهٔ بافت‌های مات حذف شدند؛ چیپ‌های ورود آزمایشی هر نقش رنگ اختصاصی گرفتند.\n- **بازطراحی لندینگ (صفحهٔ اول قبل از لاگین):** هیروی گرادیانی متحرک، آیکن‌های زندهٔ گرادیانی، نشانگر گرادیانی زیر عناوین، نوار درخشش هاور روی کارت‌ها و افکت شاین روی کارت دانلود اپ؛ هاله‌های پس‌زمینه پررنگ‌تر شدند.\n- **مستند فنی و کارکردی (PDF فارسی، ۹ صفحه):** معماری و مدل داده، ۹ نقش و کنترل دسترسی، هشت حوزهٔ قابلیت‌های کارکردی، امنیت و ممیزی، استقرار و پرتیبل، کیفیت و آزمون، تاریخچهٔ نسخه‌ها و مرجع ۲۱ ماژول API — پیوست همین ریلیز.\n- اصلاح نشان نسخه در سربرگ لندینگ/لاگین و فوتر (قبلاً v1.12 باقی مانده بود) به نسخهٔ جاری.\n\n## تأیید\n- build فرانت موفق (tsc + vite) و ارجاع افکت‌های جدید در خروجی JS ثبت شده است.\n- آزمون سرور در حالت ایزولهٔ پایتون embeddable: مسیرهای `/`، `/login`، `/intro` و هر دو تصویر برج با ۲۰۰ و بدون توکن ۴۰۱.\n- **۷۹/۷۹ آزمون بک‌اند سبز.** سند PDF با QA کامل (برچسب‌ها، فونت‌های embed شده، بدون سرریز، حاشیه‌های متقارن) تأیید شد.\n\n**اجرا (پرتیبل):** استخراج کامل zip → اجرای `START-WINDOWS.bat` — بدون نصب پایتون یا پای‌چارم؛ پورت پیش‌فرض 8076 (با `set PORT=8077` تغییر می‌کند).\n",
  "draft": false,
  "prerelease": false
}
JSON

echo "=== ساخت/بررسی ریلیز v1.14.3 ==="
HTTP=$(curl -s -o /tmp/rel1143.json -w "%{http_code}" \
  -X POST -H "$AUTH" -H "Accept: application/vnd.github+json" \
  "${API}/releases" -d @/home/z/my-project/scripts/v1143_release_notes.json)
RELID=$(python3 -c "import json;d=json.load(open('/tmp/rel1143.json'));print(d.get('id') or '')")
if [[ "$HTTP" != "201" ]]; then
  echo "POST release → HTTP ${HTTP} — گرفتن id موجود"
  RELID=$(curl -s -H "$AUTH" "${API}/releases/tags/v1.14.3" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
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

upload_asset "/home/z/my-project/download/TowerMarket-Portable-Windows-v1.14.3.zip" "TowerMarket-Portable-Windows-v1.14.3.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market-src-v1.14.3.zip" "tower-market-src-v1.14.3.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market/docs/FEATURES.fa.md" "FEATURES.fa.md" "text/markdown"
upload_asset "/home/z/my-project/download/مستند-فنی-کارکردی-بازار-برج-v1.14.3.pdf" "TowerMarket-Technical-Functional-Document-v1.14.3.pdf" "application/pdf"

echo "=== تأیید نهایی ==="
curl -s -H "$AUTH" "${API}/releases/tags/v1.14.3" | python3 -c '
import json,sys
d=json.load(sys.stdin)
print("tag:", d.get("tag_name"), "| name:", d.get("name"))
print("url:", d.get("html_url"))
for a in d.get("assets", []): print("-", a["name"], round(a["size"]/1048576,1), "MB | state:", a["state"])
'
