#!/usr/bin/env bash
# انتشار GitHub Release v1.16.2 + دارایی‌ها — اجرا: GH_TOKEN=xxx bash publish_v1162_release.sh
set -euo pipefail
REPO="hjalilvand2004-coder/tower-market"
API="https://api.github.com/repos/${REPO}"
UPLOAD="https://uploads.github.com/repos/${REPO}/releases"
AUTH="Authorization: Bearer ${GH_TOKEN}"
: "${GH_TOKEN:?GH_TOKEN تنظیم نشده — مثال: GH_TOKEN=ghp_xxx bash publish_v1162_release.sh}"

echo "=== push کد و تگ v1.16.2 ==="
PUSH_URL="https://x-access-token:${GH_TOKEN}@github.com/${REPO}.git"
git -C /home/z/my-project/download/tower-market push "$PUSH_URL" main
git -C /home/z/my-project/download/tower-market push "$PUSH_URL" v1.16.2

echo "=== ساخت ریلیز v1.16.2 ==="
HTTP=$(curl -s -o /tmp/rel1162.json -w "%{http_code}" \
  -X POST -H "$AUTH" -H "Accept: application/vnd.github+json" \
  "${API}/releases" -d @/home/z/my-project/scripts/v1162_release_notes.json)
RELID=$(python3 -c "import json;d=json.load(open('/tmp/rel1162.json'));print(d.get('id') or '')")
if [[ "$HTTP" != "201" ]]; then
  echo "POST release → HTTP ${HTTP} — گرفتن id موجود"
  RELID=$(curl -s -H "$AUTH" "${API}/releases/tags/v1.16.2" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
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

upload_asset "/home/z/my-project/download/TowerMarket-Portable-Windows-v1.16.2.zip" "TowerMarket-Portable-Windows-v1.16.2.zip" "application/zip"
upload_asset "/home/z/my-project/download/TowerMarket-Server-Deploy-v1.16.2.zip" "TowerMarket-Server-Deploy-v1.16.2.zip" "application/zip"
upload_asset "/home/z/my-project/download/tower-market-src-v1.16.2.zip" "tower-market-src-v1.16.2.zip" "application/zip"
upload_asset "/home/z/my-project/download/WINDOWS-SERVER-DEPLOY-188.212.96.235.md" "WINDOWS-SERVER-DEPLOY-188.212.96.235.md" "text/markdown"
upload_asset "/home/z/my-project/download/tower-market/docs/FEATURES.fa.md" "FEATURES.fa.md" "text/markdown"

echo "=== تأیید نهایی ==="
curl -s -H "$AUTH" "${API}/releases/tags/v1.16.2" | python3 -c '
import json,sys
d=json.load(sys.stdin)
print("tag:", d.get("tag_name"), "| name:", d.get("name"))
print("assets:", [a["name"] for a in d.get("assets", [])])
print("URL:", d.get("html_url"))'
