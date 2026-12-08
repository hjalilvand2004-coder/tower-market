#!/usr/bin/env bash
# نصب خودکار بازار برج روی سرور شما — به‌صورت سرویس systemd روی پورت 8076
# اجرا روی خودِ سرور (188.212.96.235) با دسترسی root:
#   bash INSTALL-ON-YOUR-SERVER.sh
set -e

IP="188.212.96.235"; PORT="8076"
SRC_DIR="$(cd "$(dirname "$0")" && pwd)/TowerMarket-Portable-Linux"
DEST="/opt/tower-market"

[ "$(id -u)" = "0" ] || { echo "✗ با root اجرا کنید: sudo bash INSTALL-ON-YOUR-SERVER.sh"; exit 1; }
[ -d "$SRC_DIR" ] || { echo "✗ پوشهٔ TowerMarket-Portable-Linux کنار این اسکریپت نیست"; exit 1; }

chmod +x "$SRC_DIR/tower-market-server" "$SRC_DIR/start.sh"
mkdir -p "$DEST"
cp -r "$SRC_DIR"/. "$DEST"/
mkdir -p "$DEST/data"

cat > /etc/systemd/system/tower-market.service <<UNIT
[Unit]
Description=Tower Market (بازار برج) on :${PORT}
After=network.target

[Service]
WorkingDirectory=${DEST}
Environment=PORT=${PORT}
Environment=AUTO_SEED_DEMO=1
ExecStart=${DEST}/tower-market-server
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now tower-market

# فایروال (هر کدام موجود بود)
if command -v firewall-cmd >/dev/null 2>&1; then
  firewall-cmd --add-port=${PORT}/tcp --permanent 2>/dev/null && firewall-cmd --reload || true
fi
if command -v ufw >/dev/null 2>&1; then
  ufw allow ${PORT}/tcp 2>/dev/null || true
fi

sleep 3
if curl -sf -m 8 "http://127.0.0.1:${PORT}/api/v1/public/stats" >/dev/null; then
  echo "✓ نصب کامل شد — سرویس فعال است:  systemctl status tower-market"
  echo "✓ آدرس عمومی:  http://${IP}:${PORT}"
  echo "✓ مستندات API: http://${IP}:${PORT}/api/docs"
  echo "✓ لاگ زنده:    journalctl -u tower-market -f"
  echo ""
  echo "⚠ یادآوری: در پنل ابری سرور، پورت ${PORT}/TCP را در گروه امنیتی (Security Group) باز کنید."
else
  echo "✗ سرویس بالا نیامد — بررسی: journalctl -u tower-market -n 50 --no-pager"
fi
