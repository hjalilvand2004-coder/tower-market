#!/usr/bin/env bash
# بستهٔ استقرار لینوکسی v1.16.2 (deploy.sh + systemd + backend + frontend_dist)
set -euo pipefail
V="1.16.2"
REPO="/home/z/my-project/download/tower-market"
KIT="/tmp/deploy-kit-v${V}"
OUT="/home/z/my-project/download/TowerMarket-Server-Deploy-v${V}.zip"

rm -rf "$KIT"; mkdir -p "$KIT"
cp -r "$REPO/backend" "$KIT/backend"
cp -r "$REPO/frontend/dist" "$KIT/frontend_dist"
find "$KIT" -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name "data" -o -name "uploads" \) -exec rm -rf {} + 2>/dev/null || true

cat > "$KIT/deploy.sh" <<'EOS'
#!/usr/bin/env bash
# ── استقرار «بازار برج» روی سرور لینوکسی — پورت 8074 ─────────────────────────
# اجرا روی سرور:  sudo bash deploy.sh  [مسیر مقصد، پیش‌فرض /opt/tower-market]
set -euo pipefail

DEST="${1:-/opt/tower-market}"
PORT=8074
SRCDIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== ۱) python3 و venv ==="
if ! command -v python3 >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1; then
    apt-get update -y && apt-get install -y python3 python3-venv python3-pip curl
  elif command -v dnf >/dev/null 2>&1; then
    dnf install -y python3 python3-pip curl
  else
    echo "!! python3 یافت نشد — دستی نصب کنید و دوباره اجرا کنید" >&2; exit 1
  fi
fi

echo "=== ۲) کپی فایل‌ها به $DEST ==="
mkdir -p "$DEST" "$DEST/data"
rm -rf "$DEST/backend" "$DEST/frontend_dist"
cp -r "$SRCDIR/backend" "$DEST/backend"
cp -r "$SRCDIR/frontend_dist" "$DEST/frontend_dist"

echo "=== ۳) محیط مجازی و وابستگی‌ها ==="
[ -d "$DEST/venv" ] || python3 -m venv "$DEST/venv"
"$DEST/venv/bin/pip" install --upgrade pip -q
"$DEST/venv/bin/pip" install -r "$DEST/backend/requirements.txt" -q

echo "=== ۴) فایل تنظیمات .env ==="
cat > "$DEST/.env" <<EOF
# بازار برج — پیکربندی استقرار (PORT پیش‌فرض 8074)
HOST=0.0.0.0
PORT=$PORT
DATABASE_URL=sqlite:///$DEST/data/tower.db
FRONTEND_DIST=$DEST/frontend_dist
AUTO_SEED_DEMO=1
EOF

echo "=== ۵) سرویس systemd ==="
if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
  cat > /etc/systemd/system/tower-market.service <<EOF
[Unit]
Description=Tower Market (بازار برج) — FastAPI on :$PORT
After=network.target

[Service]
Type=simple
EnvironmentFile=$DEST/.env
WorkingDirectory=$DEST/backend
ExecStart=$DEST/venv/bin/python portable_server.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable --now tower-market
else
  echo "systemd یافت نشد — اجرای دستی با start-manual.sh"
  cat > "$DEST/start-manual.sh" <<EOF
#!/usr/bin/env bash
cd "$DEST/backend"
set -a; source "$DEST/.env"; set +a
nohup "$DEST/venv/bin/python" portable_server.py > "$DEST/server.log" 2>&1 &
echo "PID: \$! — لاگ: $DEST/server.log"
EOF
  chmod +x "$DEST/start-manual.sh"
  bash "$DEST/start-manual.sh"
fi

echo "=== ۶) باز کردن پورت در فایروال محلی (در صورت وجود) ==="
command -v ufw >/dev/null 2>&1 && ufw allow "$PORT/tcp" || true
if command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
  firewall-cmd --add-port="$PORT/tcp" --permanent && firewall-cmd --reload
fi

echo "=== ۷) بررسی محلی ==="
sleep 4
CODE=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:$PORT/" || echo 000)
if [ "$CODE" = "200" ]; then
  echo "✅ سامانه بالا آمد: http://127.0.0.1:$PORT/"
  echo "→ آدرس عمومی کلاینت‌ها: http://SERVER-IP:$PORT/  (اینجا: http://188.212.96.235:$PORT/)"
  echo "⚠ اگر از بیرون باز نشد: پورت $PORT را در پنل دیتاسنتر/فایروال ارائه‌دهنده هم باز کنید."
else
  echo "!! پاسخ $CODE — لاگ: journalctl -u tower-market -n 40  (یا $DEST/server.log)"
fi
EOS
chmod +x "$KIT/deploy.sh"

cat > "$KIT/DEPLOY-README.fa.md" <<EOS
# استقرار «بازار برج» روی سرور لینوکسی — v${V} — آدرس هدف: http://188.212.96.235:8074

سه دستور تا بالا آمدن (بسته را اول با scp به سرور بفرستید):

\`\`\`bash
scp TowerMarket-Server-Deploy-v${V}.zip root@188.212.96.235:/root/
ssh root@188.212.96.235
cd /root && unzip TowerMarket-Server-Deploy-v${V}.zip && bash TowerMarket-Server-Deploy-v${V}/deploy.sh
\`\`\`

- سرویس systemd روی 0.0.0.0:8074 با ری‌استارت خودکار و اجرا هنگام بوت
- دیتابیس SQLite در /opt/tower-market/data/tower.db — پشتیبان: کپی همین فایل
- حساب‌های دمو: ابرمدیر 09120000000 · مدیر برج 09120000001 · فروشندهٔ خرد 09120000002 · ساکن خریدار 09120000003 · نمایندهٔ تحویل 09120000005
- OTP حالت توسعه پیش‌فرض روشن است (کد ورود در صفحهٔ ورود نمایش داده می‌شود)؛ پس از وصل کردن درگاه پیامک، متغیر OTP_DEV_MODE=false را به /opt/tower-market/.env اضافه و سرویس را ری‌استارت کنید.
- اگر روی خود سرور جواب می‌دهد ولی از بیرون نه: پورت 8074 در پنل دیتاسنتر هم باز شود.
- تأیید از بیرون: curl http://188.212.96.235:8074/api/v1/public/stats
- برای سرور ویندوز، بستهٔ TowerMarket-Portable-Windows-v${V}.zip را استفاده کنید (راهنمای WINDOWS-SERVER-DEPLOY).
EOS

( cd "$KIT" && rm -f "$OUT" && zip -rq "$OUT" . )
ls -lh "$OUT"
echo "DONE"
