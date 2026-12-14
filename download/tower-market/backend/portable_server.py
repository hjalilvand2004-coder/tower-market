"""نقطهٔ ورود نسخهٔ پرتیبل — اجرا:  python portable_server.py  (یا باینری ساخته‌شده)
استقرار روی سرور: پورت پیش‌فرض 8074 (قابل تغییر با متغیر محیطی PORT) —
روی سرور عمومی (مثلاً 188.212.96.235) کلاینت‌ها با http://SERVER-IP:8074 وارد می‌شوند."""
import os
import sys

# پایتون embeddable ویندوز به‌دلیل وجود فایل python312._pth در «حالت ایزوله» اجرا می‌شود
# و برخلاف پایتون معمولی، پوشهٔ اسکریپت را به sys.path اضافه نمی‌کند — پس خودمان پوشهٔ
# همین فایل را در ابتدای مسیر قرار می‌دهیم تا `import app` (کد بک‌اند کنار همین اسکریپت)
# پیدا شود؛ در اجرای معمولی هم بی‌ضرر است (مسیر تکراری درج می‌شود).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn

from app.main import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8074")), log_level="info")
