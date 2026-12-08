#!/bin/bash
# جایگزینی دارایی‌های ریلیز v1.7.0 با نسخهٔ UI جدید (لندینگ + لاگین جدید)
set -e
TOKEN="${GH_TOKEN:?}"
REPO="hjalilvand2004-coder/tower-market"
AUTH="Authorization: token $TOKEN"
RID=472866586
DL=/home/z/my-project/download

# حذف دارایی‌های قدیمی سه‌گانه
for NAME in TowerMarket-Portable-Linux.zip TowerMarket-Portable-Windows.zip tower-market-src.zip; do
  AID=$(curl -s -H "$AUTH" "https://api.github.com/repos/$REPO/releases/$RID/assets" \
    | python3 -c "import json,sys;print(next((a['id'] for a in json.load(sys.stdin) if a['name']=='$NAME'),''))")
  if [ -n "$AID" ]; then
    curl -s -X DELETE -H "$AUTH" "https://api.github.com/repos/$REPO/releases/assets/$AID"
    echo "deleted: $NAME"
  fi
done

up() {
  curl -s -H "$AUTH" -H "Content-Type: application/octet-stream" --data-binary @"$DL/$1" \
    "https://uploads.github.com/repos/$REPO/releases/$RID/assets?name=$1" \
    | grep -o '"state": "[a-z]*"' | head -1
}
echo "upload linux:"; up TowerMarket-Portable-Linux.zip
echo "upload windows:"; up TowerMarket-Portable-Windows.zip
echo "upload src:"; up tower-market-src.zip
echo done
