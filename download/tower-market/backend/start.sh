#!/usr/bin/env bash
# اجرای یک‌کلیکی بازار برج — لینوکس/مک (پورت پیش‌فرض: 8076)
cd "$(dirname "$0")"
export AUTO_SEED_DEMO="${AUTO_SEED_DEMO:-1}"
export PORT="${PORT:-8076}"
echo "=================================================="
echo "  Tower Market - Portable Server (Linux/macOS)"
echo "  URL:  http://localhost:${PORT}"
echo "  Docs: http://localhost:${PORT}/api/docs"
echo "  Stop: press Ctrl+C"
echo "=================================================="
./tower-market-server
