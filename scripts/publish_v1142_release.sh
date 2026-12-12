#!/usr/bin/env bash
# انتشار GitHub Release v1.14.2 (تصویر برج وابسته به تم) + دارایی‌ها
set -euo pipefail
REPO="hjalilvand2004-coder/tower-market"
API="https://api.github.com/repos/${REPO}"
UPLOAD="https://uploads.github.com/repos/${REPO}/releases"
AUTH="Authorization: Bearer ${GH_TOKEN}"

cat > /home/z/my-project/scripts/v1142_release_notes.json <<'JSON'
{
  "tag_name": "v1.14.2",
  "target_commitish": "main",
  "name": "بازار برج v1.14.2 — تصویر برج وابسته به تم",
  "body": "## تازه‌ها\n- **تصویر برج در داشبورد خوش‌آمد (بعد از لاگین) اکنون وابسته به تم است:**\n  - تم **روز** → همان `imageborj.png`\n  - تم **شب** → تصویر جدید `imageborj2.png` (تصویر شب برج)\n- با toggle تم در هدر، تصویر بلافاصله و بدون نوسازی صفحه عوض می‌شود؛ انتخاب تم در `localStorage` (`tower_market_theme`) ذخیره می‌شود و پس از ورود بعدی همان تصویر مناسب نمایش داده می‌شود.\n\n## تأیید\n- build فرانت موفق و ارجاع شرطی تصویر در خروجی JS ثبت شده است.\n- در بستهٔ پرتیبل، هر دو تصویر با کد 200 سرو می‌شوند و آزمون حالت ایزولهٔ پایتون embeddable سبز است.\n- **۷۹/۷۹ آزمون بک‌اند سبز.**\n\n**اجرا (پرتیبل):** استخراج کامل zip → اجرای `START-WINDOWS.bat` — بدون نصب پایتون یا پای‌چارم. اگر پورت 8076 مشغول بود: `set PORT=8077` و اجرای مجدد.\n",
  "draft": false,
  "prerelease": false
}
JSON

echo "=== ساخت/بررسی ریلیز v1.14.2 ==="
HTTP=$(curl -s -o /tmp/rel1142.json -w "%{http_code}" \
  -X POST -H "$AUTH" -H "Accept: application/vnd.github+json" \
  "${API}/releases" -d @/home/z/my-project/scripts/v1142_release_notes.json)
RELID=$(python3 -c "import json;d=json.load(open('/tmp/rel1142.json'));print(d.get('id') or '')")
if [[ "$HTTP" != "201" ]]; then
  echo "POST release → HTTP ${HTTP} — گرفتن id موجود"
  RELID=$(curl -s -H "$AUTH" "${API}/releases/tags/v1.14.2" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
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

upload_asset "/home/z/my-project/download/TowerMarket-Portable-Windows-v1.14.2.zip" "TowerMarket-Portable-Windows-v1.14.2.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market-src-v1.14.2.zip" "tower-market-src-v1.14.2.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market/docs/FEATURES.fa.md" "FEATURES.fa.md" "text/markdown"

echo "=== تأیید نهایی ==="
curl -s -H "$AUTH" "${API}/releases/tags/v1.14.2" | python3 -c '
import json,sys
d=json.load(sys.stdin)
print("tag:", d.get("tag_name"), "| name:", d.get("name"))
print("url:", d.get("html_url"))
for a in d.get("assets", []): print("-", a["name"], round(a["size"]/1048576,1), "MB | state:", a["state"])
'
