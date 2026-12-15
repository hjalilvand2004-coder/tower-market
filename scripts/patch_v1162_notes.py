# افزودن بخش APK به یادداشت ریلیز v1.16.2 (بدون دست‌بردن به بقیهٔ متن)
import json

P = "/home/z/my-project/scripts/v1162_release_notes.json"
d = json.load(open(P, encoding="utf-8"))
body = d["body"]

apk_bullet = (
    "- **نسخهٔ اندروید 1.16.2 (ناتیف):** صفحهٔ آغاز کیهانی بومی — گرادیان شبانهٔ سرمه‌ای با "
    "ستاره‌های چشمک‌زن، هالهٔ صورتی/فیروزه‌ای، آیکون برج و چیپ نسخه — با انتقال نرم (fade) به "
    "صفحهٔ اول سامانه؛ اتصال مستقیم به `http://188.212.96.235:8074`؛ صفحهٔ خطای جدید با "
    "دکمهٔ «تلاش دوباره»؛ آیکون لانچر کیهانی جدید.\n"
)
anchor = "## 📦 بسته‌ها"
body = body.replace(anchor, apk_bullet + "\n" + anchor, 1)

apk_row = "| `TowerMarket-Mobile-1.16.2.apk` | نسخهٔ اندروید ناتیف (اندروید ۶+) — صفحهٔ اول کیهانی؛ اتصال به سرور 8074 |\n"
marker = "| `WINDOWS-SERVER-DEPLOY-188.212.96.235.md` |"
body = body.replace(marker, apk_row + marker, 1)

warn = "\n## 📱 نکتهٔ نصب نسخهٔ اندروید\nکلید امضای APK در این نسخه تمدید شده است؛ اگر نسخهٔ قبلی (1.12 یا قدیمی‌تر) روی دستگاه نصب است، اول آن را **حذف (Uninstall)** کنید و بعد APK جدید را نصب کنید. صفحهٔ اول برنامه صفحهٔ آغاز کیهانی جدید است و پس از اتصال به سرور، UI کیهانی v1.16.2 باز می‌شود."
if warn.strip()[:8] not in body:
    body += warn

d["body"] = body
json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("patched:", len(body), "chars")
