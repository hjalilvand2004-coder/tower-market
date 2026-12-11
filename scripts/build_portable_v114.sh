#!/usr/bin/env bash
# ساخت بستهٔ پرتیبل ویندوز v1.14.0 — بدون نیاز به پایتون/پای‌چارم روی سیستم مقصد
# ساختار (مطابق ریلیزهای قبلی): ROOT/python (embeddable) + app + alembic +
# portable_server.py + frontend_dist + START-WINDOWS.bat + README-RUN-FIRST.txt + data/
set -euo pipefail

V="1.14.2"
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
# «..» پوشهٔ ریشهٔ بسته (کنار portable_server.py) را هم به sys.path می‌دهد —
# پایتون embeddable با ._pth در حالت ایزوله اجرا می‌شود و پوشهٔ اسکریپت را
# خودش اضافه نمی‌کند؛ این خط + bootstrap داخل portable_server.py هر دو ضمانت‌اند (v1.14.1).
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
# dist-infoهای دانلودی pip را در wheelها نگه می‌داریم — لازم نیست حذف شود

echo "== 5) کد بک‌اند + سرور پرتیبل =="
mkdir -p "$BUNDLE/app"
cp -r "$REPO/backend/app/." "$BUNDLE/app/"
# پاک‌سازی کش‌های بیهوده
find "$BUNDLE/app" -type d -name "__pycache__" -prune -exec rm -rf {} + 2>/dev/null || true
cp "$REPO/backend/portable_server.py" "$BUNDLE/"
if [ -d "$REPO/backend/alembic" ]; then cp -r "$REPO/backend/alembic" "$BUNDLE/alembic"; fi
cp "$REPO/backend/requirements.txt" "$BUNDLE/requirements-src.txt" 2>/dev/null || true
mkdir -p "$BUNDLE/data"

echo "== 6) فرانت ساخته‌شده =="
cp -r "$REPO/frontend/dist" "$BUNDLE/frontend_dist"

echo "== 7) لانچر و راهنما =="
sed -e "s/v1\.13\.0/v${V}/" -e "s/v1\.13/v${V}/" \
    "$REPO/backend/START-WINDOWS.bat" > "$BUNDLE/START-WINDOWS.bat"
sed -e "s/v1\.13/v${V}/g" -e "s/1\.13\.0/${V}/g" \
    "$REPO/backend/README-RUN-FIRST.txt" > "$BUNDLE/README-RUN-FIRST.txt"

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
# ضمانت اصلاح v1.14.1 — bootstrap sys.path داخل portable_server بسته باید باشد
if ! grep -q "sys.path.insert" "$BUNDLE/portable_server.py"; then
  echo "MISSING: sys.path bootstrap در portable_server.py"; exit 1
fi
if ! grep -q '^\.\.$' "$BUNDLE/python/python312._pth"; then
  echo "MISSING: خط «..» در python312._pth"; exit 1
fi
echo "OK: sys.path bootstrap + ._pth (..)"
echo "DONE: $OUT"
