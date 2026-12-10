#!/usr/bin/env bash
# بازسازی zip ویندوز با لانچر مقاوم + آپلود جایگزین در ریلیز v1.12.0
set -e
SRC=/home/z/my-project/download/tower-market
OUT=/home/z/my-project/download
WORK=/tmp/v110pack
cd "$WORK"
rm -rf winpkg && mkdir winpkg
unzip -q TowerMarket-Portable-Windows.zip -d winpkg
W=winpkg/TowerMarket-Portable-Windows
rm -rf "$W/app" "$W/frontend_dist"
cp -r "$SRC/backend/app" "$W/app"
cp -r "$SRC/frontend/dist" "$W/frontend_dist"
cp "$SRC/backend/START-WINDOWS.bat" "$W/START-WINDOWS.bat"
cp "$SRC/backend/README-RUN-FIRST.txt" "$W/README-RUN-FIRST.txt"
mkdir -p "$W/data"
cd winpkg && rm -f "$OUT/TowerMarket-Portable-Windows.zip" \
  && zip -qr "$OUT/TowerMarket-Portable-Windows.zip" TowerMarket-Portable-Windows
echo "win rebuilt: $(du -h "$OUT/TowerMarket-Portable-Windows.zip" | cut -f1)"
# تأیید محتوا
unzip -l "$OUT/TowerMarket-Portable-Windows.zip" | grep -E "START-WINDOWS.bat|README-RUN-FIRST|python.exe|portable_server" | head -5

AUTH="Authorization: token $GH_TOKEN"
REPO="hjalilvand2004-coder/tower-market"
RID=$(curl -s -H "$AUTH" "https://api.github.com/repos/$REPO/releases/tags/v1.12.0" | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "release id: $RID"
# حذف دارایی قدیمی سپس آپلود جدید
OLD=$(curl -s -H "$AUTH" "https://api.github.com/repos/$REPO/releases/$RID/assets" | python3 -c "
import json,sys
for a in json.load(sys.stdin):
    if a['name']=='TowerMarket-Portable-Windows.zip': print(a['id'])")
if [ -n "$OLD" ]; then
  curl -s -X DELETE -H "$AUTH" "https://api.github.com/repos/$REPO/releases/assets/$OLD" -o /dev/null
  echo "old asset deleted: $OLD"
fi
curl -s -H "$AUTH" -H "Content-Type: application/octet-stream" \
  --data-binary @"$OUT/TowerMarket-Portable-Windows.zip" \
  "https://uploads.github.com/repos/$REPO/releases/$RID/assets?name=TowerMarket-Portable-Windows.zip" \
  | grep -o '"state": "[a-z]*"' | head -1
echo "↑ new Windows zip uploaded"
