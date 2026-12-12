#!/usr/bin/env bash
# انتشار GitHub Release v1.16.0 (حکمرانی قابل کنترل) + دارایی‌ها
set -euo pipefail
REPO="hjalilvand2004-coder/tower-market"
API="https://api.github.com/repos/${REPO}"
UPLOAD="https://uploads.github.com/repos/${REPO}/releases"
AUTH="Authorization: Bearer ${GH_TOKEN}"

echo "=== ساخت/بررسی ریلیز v1.16.0 ==="
HTTP=$(curl -s -o /tmp/rel1160.json -w "%{http_code}" \
  -X POST -H "$AUTH" -H "Accept: application/vnd.github+json" \
  "${API}/releases" -d @/home/z/my-project/scripts/v1160_release_notes.json)
RELID=$(python3 -c "import json;d=json.load(open('/tmp/rel1160.json'));print(d.get('id') or '')")
if [[ "$HTTP" != "201" ]]; then
  echo "POST release → HTTP ${HTTP} — گرفتن id موجود"
  RELID=$(curl -s -H "$AUTH" "${API}/releases/tags/v1.16.0" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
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

upload_asset "/home/z/my-project/download/TowerMarket-Portable-Windows-v1.16.0.zip" "TowerMarket-Portable-Windows-v1.16.0.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market-src-v1.16.0.zip" "tower-market-src-v1.16.0.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market/docs/FEATURES.fa.md" "FEATURES.fa.md" "text/markdown"
upload_asset "/home/z/my-project/download/مستند-فنی-کارکردی-بازار-برج-v1.16.0.pdf" "TowerMarket-Technical-Functional-Document-v1.16.0.pdf" "application/pdf"

echo "=== تأیید نهایی ==="
curl -s -H "$AUTH" "${API}/releases/tags/v1.16.0" | python3 -c '
import json,sys
d=json.load(sys.stdin)
print("tag:", d.get("tag_name"), "| name:", d.get("name"))
print("url:", d.get("html_url"))
for a in d.get("assets", []): print("-", a["name"], round(a["size"]/1048576,1), "MB | state:", a["state"])
'
