"""نقطهٔ ورود نسخهٔ پرتیبل — اجرا:  python portable_server.py  (یا باینری ساخته‌شده)"""
import uvicorn

from app.main import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
