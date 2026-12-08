#!/bin/bash
# به‌روزرسانی دارایی‌های v1.8.0 — جایگزینی زیپ‌ها پس از اصلاح لانچر (پورت 8076)
set -e
TOKEN="${GH_TOKEN:?}"
REPO="hjalilvand2004-coder/tower-market"
AUTH="Authorization: token $TOKEN"
DL=/home/z/my-project/download
REL=$(curl -s -H "$AUTH" https://api.github.com/repos/$REPO/releases/tags/v1.8.0)
RID=$(echo "$REL" | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "release id: $RID"
for NAME in TowerMarket-Portable-Windows.zip TowerMarket-Portable-Linux.zip tower-market-src.zip; do
  AID=$(echo "$REL" | python3 -c "import json,sys;[print(a['id']) for a in json.load(sys.stdin)['assets'] if a['name']=='$NAME']")
  for A in $AID; do curl -s -X DELETE -H "$AUTH" "https://api.github.com/repos/$REPO/releases/assets/$A" && echo "deleted $NAME ($A)"; done
done
up() { curl -s -H "$AUTH" -H "Content-Type: application/zip" --data-binary @"$2" \
  "https://uploads.github.com/repos/$REPO/releases/$RID/assets?name=$3" | grep -o '"state": "[a-z]*"' | head -1; }
up "$RID" "$DL/TowerMarket-Portable-Windows.zip" "TowerMarket-Portable-Windows.zip"
up "$RID" "$DL/TowerMarket-Portable-Linux.zip" "TowerMarket-Portable-Linux.zip"
up "$RID" "$DL/tower-market-src.zip" "tower-market-src.zip"
echo done
