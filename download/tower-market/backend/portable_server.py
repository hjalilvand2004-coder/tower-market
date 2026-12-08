"""نقطهٔ ورود نسخهٔ پرتیبل — اجرا:  python portable_server.py  (یا باینری ساخته‌شده)
استقرار روی سرور: پورت پیش‌فرض 8076 (قابل تغییر با متغیر محیطی PORT)"""
import os

import uvicorn

from app.main import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8076")), log_level="info")
