#!/usr/bin/env bash
# ساخت بسته‌های ریلیز v1.9.0 — پرتیبل ویندوز/لینوکس + سورس‌زیپ
set -e
SRC=/home/z/my-project/download/tower-market
OUT=/home/z/my-project/download
WORK=/tmp/v19pack

echo "=== 1) بستهٔ ویندوز: جایگزینی سورس و فرانت در قالب v1.8.0 ==="
cd "$WORK"
rm -rf winpkg && mkdir winpkg
unzip -q TowerMarket-Portable-Windows.zip -d winpkg
W=winpkg/TowerMarket-Portable-Windows
rm -rf "$W/app" "$W/frontend_dist"
cp -r "$SRC/backend/app" "$W/app"
cp -r "$SRC/frontend/dist" "$W/frontend_dist"
mkdir -p "$W/data"
cd winpkg && zip -qr "$OUT/TowerMarket-Portable-Windows.zip" TowerMarket-Portable-Windows && cd ..
echo "win: $(du -h "$OUT/TowerMarket-Portable-Windows.zip" | cut -f1)"

echo "=== 2) بستهٔ لینوکس: باینری جدید + فرانت جدید ==="
rm -rf linpkg && mkdir -p linpkg/TowerMarket-Portable-Linux/data
L=linpkg/TowerMarket-Portable-Linux
cp "$SRC/backend/dist/tower-market-server" "$L/tower-market-server"
chmod +x "$L/tower-market-server"
cp "$SRC/backend/start.sh" "$L/start.sh" 2>/dev/null || true
cp -r "$SRC/frontend/dist" "$L/frontend_dist"
cd linpkg && zip -qr "$OUT/TowerMarket-Portable-Linux.zip" TowerMarket-Portable-Linux && cd ..
echo "linux: $(du -h "$OUT/TowerMarket-Portable-Linux.zip" | cut -f1)"

echo "=== 3) سورس‌زیپ کامل (بدون node_modules/dist/build) ==="
rm -f "$OUT/tower-market-src.zip"
cd "$SRC" && zip -qr "$OUT/tower-market-src.zip" . \
  -x "frontend/node_modules/*" "frontend/dist/*" "backend/dist/*" "backend/build/*" \
     "backend/*.spec" ".git/*" "backend/data/*" "data/*" "**/__pycache__/*" "*.pyc"
echo "src: $(du -h "$OUT/tower-market-src.zip" | cut -f1)"
echo "ALL PACKAGES DONE"
