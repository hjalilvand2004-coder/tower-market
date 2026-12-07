#!/bin/bash
set -e
TOKEN="${GH_TOKEN:?}"
REPO="hjalilvand2004-coder/tower-market"
AUTH="Authorization: token $TOKEN"
DL=/home/z/my-project/download
REL=$(curl -s -H "$AUTH" https://api.github.com/repos/$REPO/releases/tags/v1.5.1)
RID=$(echo "$REL" | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "$REL" | grep -o '"id": [0-9]*, "node_id"' | tail -3 | grep -o '[0-9]*' | while read AID; do
  curl -s -X DELETE -H "$AUTH" "https://api.github.com/repos/$REPO/releases/assets/$AID" && echo "deleted asset $AID"
done
up() { curl -s -H "$AUTH" -H "Content-Type: application/zip" --data-binary @"$2" \
  "https://uploads.github.com/repos/$REPO/releases/$RID/assets?name=$3" | grep -o '"state": "[a-z]*"' | head -1; }
up "$RID" "$DL/TowerMarket-Portable-Windows.zip" "TowerMarket-Portable-Windows.zip"
up "$RID" "$DL/tower-market.zip" "tower-market.zip"
echo done
