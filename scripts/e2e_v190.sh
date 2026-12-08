#!/bin/bash
# e2e سریع نسخهٔ ۱٫۹ — سرور کامل (بک‌اند + فرانت بیلد‌شده) روی پورت 8076 با دادهٔ دمو
set -e
BASE=/home/z/my-project/download/tower-market
cd "$BASE/backend"
export DATABASE_URL="sqlite:////tmp/tm_e2e.db"
export AUTO_CREATE_TABLES=true
export OTP_DEV_MODE=true
rm -f /tmp/tm_e2e.db
python3 -m app.seed
nohup python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8076 > /tmp/tm_e2e_server.log 2>&1 &
echo $! > /tmp/tm_e2e_server.pid
sleep 4
echo "--- SPA root ---"
curl -s -o /dev/null -w "GET / -> HTTP %{http_code}\n" http://127.0.0.1:8076/
echo "--- openapi routes count ---"
curl -s http://127.0.0.1:8076/api/v1/openapi.json | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d['paths']), 'paths')"
