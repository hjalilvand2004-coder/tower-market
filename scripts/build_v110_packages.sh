#!/usr/bin/env bash
# ساخت بسته‌های ریلیز v1.10.0 — پرتیبل ویندوز/لینوکس + سورس‌زیپ
set -e
SRC=/home/z/my-project/download/tower-market
OUT=/home/z/my-project/download
WORK=/tmp/v110pack
mkdir -p "$WORK"

echo "=== 0) باینری PyInstaller با کد v1.10 ==="
cd "$SRC/backend"
python3 -m PyInstaller tower-market-server.spec --noconfirm 2>&1 | tail -1

echo "=== 1) قالب ویندوز از ریلیز v1.8.0 ==="
cd "$WORK"
if [ ! -f TowerMarket-Portable-Windows.zip ]; then
  curl -sL -o TowerMarket-Portable-Windows.zip \
    "https://github.com/hjalilvand2004-coder/tower-market/releases/download/v1.8.0/TowerMarket-Portable-Windows.zip"
fi
rm -rf winpkg && mkdir winpkg
unzip -q TowerMarket-Portable-Windows.zip -d winpkg
W=winpkg/TowerMarket-Portable-Windows
rm -rf "$W/app" "$W/frontend_dist"
cp -r "$SRC/backend/app" "$W/app"
cp -r "$SRC/frontend/dist" "$W/frontend_dist"
cp "$SRC/backend/START-WINDOWS.bat" "$W/START-WINDOWS.bat"     # لانچر مقاوم v1.12.1
cp "$SRC/backend/README-RUN-FIRST.txt" "$W/README-RUN-FIRST.txt"  # راهنمای اجرا
mkdir -p "$W/data"
cd winpkg && zip -qr "$OUT/TowerMarket-Portable-Windows.zip" TowerMarket-Portable-Windows && cd ..
echo "win: $(du -h "$OUT/TowerMarket-Portable-Windows.zip" | cut -f1)"

echo "=== 2) بستهٔ لینوکس ==="
rm -rf linpkg && mkdir -p linpkg/TowerMarket-Portable-Linux/data
L=linpkg/TowerMarket-Portable-Linux
cp "$SRC/backend/dist/tower-market-server" "$L/tower-market-server"
chmod +x "$L/tower-market-server"
cp "$SRC/backend/start.sh" "$L/start.sh"
cp -r "$SRC/frontend/dist" "$L/frontend_dist"
cd linpkg && zip -qr "$OUT/TowerMarket-Portable-Linux.zip" TowerMarket-Portable-Linux && cd ..
echo "linux: $(du -h "$OUT/TowerMarket-Portable-Linux.zip" | cut -f1)"

echo "=== 3) سورس‌زیپ ==="
rm -f "$OUT/tower-market-src.zip"
cd "$SRC" && zip -qr "$OUT/tower-market-src.zip" . \
  -x "frontend/node_modules/*" "frontend/dist/*" "backend/dist/*" "backend/build/*" \
     "backend/*.spec" ".git/*" "backend/data/*" "data/*" "**/__pycache__/*" "*.pyc"
echo "src: $(du -h "$OUT/tower-market-src.zip" | cut -f1)"
echo "=== 4) اسناد و APK ==="
cp "$SRC/docs/FEATURES.fa.md" "$OUT/FEATURES.fa.md"
if [ ! -f "$OUT/TowerMarket-Mobile-1.8.0.apk" ]; then
  curl -sL -o "$OUT/TowerMarket-Mobile-1.8.0.apk" \
    "https://github.com/hjalilvand2004-coder/tower-market/releases/download/v1.8.0/TowerMarket-Mobile-1.8.0.apk"
fi
echo "ALL PACKAGES DONE"
