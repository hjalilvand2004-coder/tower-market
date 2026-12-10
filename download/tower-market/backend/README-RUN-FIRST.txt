Tower Market — Portable Windows Package (v1.12)
راهنمای اجرا / How to run
==================================================

فارسی:
۱) کل فایل zip را کامل استخراج (Extract) کنید — اجرای START-WINDOWS.bat از داخل zip کار نمی‌کند.
۲) وارد پوشهٔ استخراج‌شدهٔ TowerMarket-Portable-Windows شوید.
۳) START-WINDOWS.bat را اجرا کنید — پایتون جاسازی‌شده در پوشهٔ python نیازی به نصب ندارد.
۴) مرورگر به‌صورت خودکار روی http://localhost:8076 باز می‌شود.
۵) اگر صفحهٔ ورود باز نشد، چند ثانیه صبر کنید و http://localhost:8076 را دستی باز کنید.

اگر پنجرهٔ سیاه سریع باز و بسته می‌شود (کمتر از یک ثانیه):
- محتمل‌ترین علت: نام پوشهٔ استخراج‌شده پرانتز دارد، مثل TowerMarket-Portable-Windows (1)
  که ویندوز موقع استخراج دوباره می‌سازد. پوشه را به مسیر ساده منتقل یا تغییر نام دهید:
  مثلاً C:\TowerMarket — سپس START-WINDOWS.bat را از همان‌جا اجرا کنید.
- علت دیگر: پورت 8076 توسط نسخهٔ قبلی که هنوز باز است اشغال شده — آن پنجرهٔ قدیمی را ببندید.
- نسخهٔ جدید bat هیچ پرانتزی ندارد و در هر حالت پیام خطا و «Press any key» نشان می‌دهد؛
  اگر باز هم فوری بسته شد، از خط فرمان اجرا کنید تا خروجی قابل خواندن باشد:
  Win+R → cmd → drag START-WINDOWS.bat into the window → Enter

اگر خطای «The system cannot find the path specified» دیدید:
- یعنی یا bat را از داخل zip اجرا کرده‌اید، یا استخراج ناقص بوده، یا آنتی‌ویروس python.exe را قرنطینه کرده است.
- کل zip را دوباره کامل استخراج کنید و از داخل پوشهٔ اصلی bat را اجرا کنید.
- مسیر پوشه را ساده نگه دارید (مثلاً C:\TowerMarket) — از مسیرهای دارای OneDrive یا نویسه‌های فارسی پرهیز کنید.
- اگر پوشهٔ python کنار bat نبود، یعنی استخراج ناقص است.
- راه جایگزین: اگر پایتون ۳ روی سیستم نصب است (py یا python در cmd)، bat به‌صورت خودکار از همان استفاده می‌کند؛ در این حالت باید یک‌بار وابستگی‌ها نصب شود:
  py -3 -m pip install -r requirements.txt

English:
1) Extract the WHOLE zip first — running START-WINDOWS.bat from inside the zip does NOT work.
2) Open the extracted TowerMarket-Portable-Windows folder.
3) Run START-WINDOWS.bat — the bundled python\ folder needs no installation.
4) Your browser opens http://localhost:8076 automatically.
5) If you saw "The system cannot find the path specified": you ran the bat inside the zip,
   the extraction is incomplete, or the antivirus removed python.exe. Re-extract fully,
   keep the folder at a simple path (e.g. C:\TowerMarket), and run the bat from there.
6) If the black window opens and closes in less than a second: the extracted folder name
   probably contains parentheses, like "TowerMarket-Portable-Windows (1)" (Windows adds (1)
   on a second extraction). Move/rename the folder to a simple path like C:\TowerMarket
   and run START-WINDOWS.bat from there. Also check port 8076 is not held by an older
   still-running server window.
7) Fallback: the bat auto-uses system Python (py/python) when embedded python is missing;
   then run: py -3 -m pip install -r requirements.txt

نسخهٔ ۱٫۱۲ — بازار خصوصی ساکنان برج
https://github.com/hjalilvand2004-coder/tower-market
