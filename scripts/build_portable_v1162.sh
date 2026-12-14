#!/usr/bin/env bash
# ساخت بستهٔ پرتیبل ویندوز v1.16.2 — پورت پیش‌فرض 8074 برای استقرار روی سرور عمومی
# (مطابق ریلیزهای قبلی: ROOT/python embeddable + app + alembic + portable_server.py +
#  frontend_dist + START-WINDOWS.bat + README-RUN-FIRST.txt + data/)
set -euo pipefail

V="1.16.2"
PYVER="3.12.8"
REPO="/home/z/my-project/download/tower-market"
WORK="/tmp/tmportable"
BUNDLE="$WORK/TowerMarket-Portable-Windows"
WHEELS="$WORK/wheels"
OUT="/home/z/my-project/download/TowerMarket-Portable-Windows-v${V}.zip"
PIP="/home/z/.venv/bin/pip"

rm -rf "$WORK"
mkdir -p "$BUNDLE" "$WHEELS"

echo "== 1) دانلود پایتون embeddable ویندوز (${PYVER}) =="
curl -fsSL -o "$WORK/py.zip" "https://www.python.org/ftp/python/${PYVER}/python-${PYVER}-embed-amd64.zip"
unzip -q "$WORK/py.zip" -d "$BUNDLE/python"

echo "== 2) فعال‌سازی site-packages در ._pth =="
cat > "$BUNDLE/python/python312._pth" <<'EOF'
python312.zip
..
.
Lib\site-packages
import site
EOF

echo "== 3) دانلود wheelهای ویندوز (win_amd64 / py3.12) =="
"$PIP" download --platform win_amd64 --python-version 3.12 --implementation cp \
  --only-binary=:all: \
  fastapi "uvicorn" sqlalchemy pydantic pydantic-settings alembic PyJWT httpx python-multipart \
  -d "$WHEELS" -q

echo "== 4) بازکردن wheelها در site-packages =="
mkdir -p "$BUNDLE/python/Lib/site-packages"
for w in "$WHEELS"/*.whl; do
  unzip -qo "$w" -d "$BUNDLE/python/Lib/site-packages"
done

echo "== 5) کد بک‌اند + سرور پرتیبل =="
mkdir -p "$BUNDLE/app"
cp -r "$REPO/backend/app/." "$BUNDLE/app/"
find "$BUNDLE/app" -type d -name "__pycache__" -prune -exec rm -rf {} + 2>/dev/null || true
cp "$REPO/backend/portable_server.py" "$BUNDLE/"
if [ -d "$REPO/backend/alembic" ]; then cp -r "$REPO/backend/alembic" "$BUNDLE/alembic"; fi
cp "$REPO/backend/requirements.txt" "$BUNDLE/requirements-src.txt" 2>/dev/null || true
mkdir -p "$BUNDLE/data"

echo "== 6) فرانت ساخته‌شده (v1.16.2) =="
cp -r "$REPO/frontend/dist" "$BUNDLE/frontend_dist"

echo "== 7) لانچر و راهنما =="
sed -e "s/v1\.16\.2/v${V}/g" "$REPO/backend/START-WINDOWS.bat" > "$BUNDLE/START-WINDOWS.bat"
sed -e "s/v1\.16\.2/v${V}/g" "$REPO/backend/README-RUN-FIRST.txt" > "$BUNDLE/README-RUN-FIRST.txt"

echo "== 8) ساخت zip =="
( cd "$BUNDLE" && zip -rq "$OUT" . )
ls -lh "$OUT"

echo "== 9) صحت‌سنجی ساختار =="
for f in "python/python.exe" "python/Lib/site-packages/fastapi" \
         "app/main.py" "portable_server.py" "frontend_dist/index.html" \
         "frontend_dist/imageborj.png" "START-WINDOWS.bat" "README-RUN-FIRST.txt"; do
  if [ ! -e "$BUNDLE/$f" ]; then echo "MISSING: $f"; exit 1; fi
  echo "OK: $f"
done
echo "== 10) صحت‌سنجی پورت و نسخه =="
grep -q 'set PORT=8074' "$BUNDLE/START-WINDOWS.bat" || { echo "MISSING: PORT=8074 در bat"; exit 1; }
grep -q '"8074"' "$BUNDLE/portable_server.py" || { echo "MISSING: 8074 در portable_server.py"; exit 1; }
grep -q '188.212.96.235:%PORT%' "$BUNDLE/START-WINDOWS.bat" || { echo "MISSING: clients URL در bat"; exit 1; }
grep -q "v${V}" "$BUNDLE/README-RUN-FIRST.txt" || { echo "MISSING: نسخه در README"; exit 1; }
grep -q "sys.path.insert" "$BUNDLE/portable_server.py" || { echo "MISSING: sys.path bootstrap"; exit 1; }
grep -q '^\.\.$' "$BUNDLE/python/python312._pth" || { echo "MISSING: خط «..» در ._pth"; exit 1; }
echo "OK: PORT=8074 + clients URL + sys.path bootstrap + ._pth (..)"
echo "DONE: $OUT"
