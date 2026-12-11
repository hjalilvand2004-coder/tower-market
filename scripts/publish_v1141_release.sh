#!/usr/bin/env bash
# انتشار GitHub Release v1.14.1 (رفع اجرای پرتیبل) + دارایی‌ها + هشدار روی v1.14.0
set -euo pipefail
REPO="hjalilvand2004-coder/tower-market"
API="https://api.github.com/repos/${REPO}"
UPLOAD="https://uploads.github.com/repos/${REPO}/releases"
AUTH="Authorization: Bearer ${GH_TOKEN}"

cat > /home/z/my-project/scripts/v1141_release_notes.json <<'JSON'
{
  "tag_name": "v1.14.1",
  "target_commitish": "main",
  "name": "بازار برج v1.14.1 — رفع اجرای بستهٔ پرتیبل ویندوز",
  "body": "این نسخه فقط یک اصلاح بسته‌بندی دارد و کد سامانه تغییری نکرده است. اگر بستهٔ پرتیبل v1.14.0 را دانلود کرده‌اید و با خطای زیر مواجه شدید، از بستهٔ این نسخه استفاده کنید:\n\n```\nModuleNotFoundError: No module named 'app'\n```\n\n## علت\nپایتون embeddable ویندوز به‌دلیل وجود فایل `python312._pth` در **حالت ایزوله** اجرا می‌شود و برخلاف پایتون معمولی، پوشهٔ اسکریپت (`portable_server.py` و پوشهٔ `app` کنار آن) را به `sys.path` اضافه نمی‌کند — بنابراین `import app` شکست می‌خورد.\n\n## رفع (هر دو ضمانت با هم)\n1. **bootstrap مسیر در `portable_server.py`:** پوشهٔ خود اسکریپت پیش از ایمپورت در ابتدای `sys.path` قرار می‌گیرد.\n2. **خط `..` در `python312._pth`:** ریشهٔ بسته همیشه روی مسیر ایمپورت است.\n\n## تأیید\n- بازتولید و تأیید با شبیه‌سازی حالت ایزوله (`python -I`) روی محتوای واقعی بسته: سرور بالا می‌آید، SPA و تصویر برج 200، `/api/v1/me/dashboard` ثبت‌شده و بدون توکن 401، seed دمو ۹۲ جدول.\n- **۷۹/۷۹ آزمون سبز.**\n\n**اجرا:** استخراج کامل zip → اجرای `START-WINDOWS.bat` (بدون نیاز به نصب پایتون یا پای‌چارم). اگر پورت 8076 مشغول بود: `set PORT=8077` و اجرای مجدد.\n",
  "draft": false,
  "prerelease": false
}
JSON

echo "=== ساخت/بررسی ریلیز v1.14.1 ==="
HTTP=$(curl -s -o /tmp/rel1141.json -w "%{http_code}" \
  -X POST -H "$AUTH" -H "Accept: application/vnd.github+json" \
  "${API}/releases" -d @/home/z/my-project/scripts/v1141_release_notes.json)
RELID=$(python3 -c "import json;d=json.load(open('/tmp/rel1141.json'));print(d.get('id') or '')")
if [[ "$HTTP" != "201" ]]; then
  echo "POST release → HTTP ${HTTP} — گرفتن id موجود"
  RELID=$(curl -s -H "$AUTH" "${API}/releases/tags/v1.14.1" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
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

upload_asset "/home/z/my-project/download/TowerMarket-Portable-Windows-v1.14.1.zip" "TowerMarket-Portable-Windows-v1.14.1.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market-src-v1.14.1.zip" "tower-market-src-v1.14.1.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market/docs/FEATURES.fa.md" "FEATURES.fa.md" "text/markdown"

echo "=== هشدار روی ریلیز v1.14.0 ==="
python3 - <<'PY'
import json, os, urllib.request
req = urllib.request.Request(
    "https://api.github.com/repos/hjalilvand2004-coder/tower-market/releases/tags/v1.14.0",
    headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})
rel = json.load(urllib.request.urlopen(req))
body = rel.get("body") or ""
if not body.startswith("> **"):
    body = ("> **توجه:** اگر بستهٔ پرتیبل ویندوز این نسخه را دانلود کرده‌اید و با خطای "
            "`ModuleNotFoundError: No module named 'app'` مواجه شدید، لطفاً از "
            "[v1.14.1](https://github.com/hjalilvand2004-coder/tower-market/releases/tag/v1.14.1) استفاده کنید.\n\n" + body)
data = json.dumps({"body": body}).encode()
req2 = urllib.request.Request(rel["url"], data=data, method="PATCH",
    headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})
urllib.request.urlopen(req2)
print("هشدار به v1.14.0 اضافه شد")
PY

echo "=== تأیید نهایی ==="
curl -s -H "$AUTH" "${API}/releases/tags/v1.14.1" | python3 -c '
import json,sys
d=json.load(sys.stdin)
print("tag:", d.get("tag_name"), "| name:", d.get("name"))
print("url:", d.get("html_url"))
for a in d.get("assets", []): print("-", a["name"], round(a["size"]/1048576,1), "MB | state:", a["state"])
'
