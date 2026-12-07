#!/bin/bash
set -e
TOKEN="${GH_TOKEN:?set GH_TOKEN}"
REPO="hjalilvand2004-coder/tower-market"
AUTH="Authorization: token $TOKEN"
DL=/home/z/my-project/download
V151=$(curl -s -H "$AUTH" -H "Content-Type: application/json" -X POST \
  https://api.github.com/repos/$REPO/releases -d '{
  "tag_name": "v1.5.1",
  "name": "v1.5.1 — اصلاح پرتیبل ویندوز: باز شدن مرورگر و بنر روی پورت درست 8074",
  "body": "## 🐛 اصلاح\n- در START-WINDOWS.bat بنر و لینکِ بازشوندهٔ مرورگر اشتباهاً **8000** بود در حالی که سرور روی **8074** اجرا می‌شود → مرورگر به آدرس اشتباه باز می‌شد و بهنظر می‌رسید برنامه اجرا نشده.\n- اکنون بنر و مرورگر هر دو روی **http://localhost:8074** هستند.\n- آدرس صحیح: `http://localhost:8074` (یا از بیرون سرور: `http://188.212.96.235:8074`)"
}' | grep -o '"id": [0-9]*' | head -1 | grep -o '[0-9]*')
echo "release id: $V151"
up() { curl -s -H "$AUTH" -H "Content-Type: application/zip" --data-binary @"$2" \
  "https://uploads.github.com/repos/$REPO/releases/$1/assets?name=$3" | grep -o '"state": "[a-z]*"' | head -1; }
up "$V151" "$DL/TowerMarket-Portable-Windows.zip" "TowerMarket-Portable-Windows.zip"
up "$V151" "$DL/tower-market.zip" "tower-market.zip"
up "$V151" "$DL/TowerMarket-Portable-Linux.zip" "TowerMarket-Portable-Linux.zip"
echo done
