# بازار برج — نسخهٔ اندروید (APK بومی)

اپلیکیشن اندرویدی سامانهٔ بازار برج؛ پوستهٔ بومی WebView روی رابط واکنش‌گرای React
سامانه، با صفحهٔ خطای فارسی و دکمهٔ «تلاش دوباره»، حفظ وضعیت هنگام چرخش صفحه و
پشتیبانی دکمهٔ بازگشت درون وب‌ویو.

## مشخصات

| مورد | مقدار |
|---|---|
| نام نمایشی | بازار برج |
| Package | `com.towermarket.app` |
| نسخه | 1.6.0 (versionCode 1) |
| حداقل اندروید | 6.0 (API 23) |
| نسخهٔ هدف | Android 14 (API 34) |
| آدرس سرور | `http://188.212.96.235:8076/` (ثابت `BASE_URL` در `MainActivity.java`) |
| امضا | کلید debug داخل `build/` با apksigner — برای انتشار در فروشگاه، امضای release لازم است |

## نصب روی گوشی

1. فایل `TowerMarket-Mobile-1.7.0.apk` را به گوشی منتقل کنید و بازش کنید.
2. در پرسش «نصب از منابع ناشناس» اجازهٔ نصب را بدهید (APK خارج از پلی‌استور است).
3. آیکون «بازار برج» اجرا می‌شود و مستقیماً به سامانه وصل می‌شود.
   توجه: تا زمانی که سرور روی `188.212.96.235:8076` بالا نیاید، صفحهٔ خطا با
   «تلاش دوباره» نمایش داده می‌شود — بستهٔ استقرار سرور در ریلیز موجود است
   (`TowerMarket-Deploy-188.212.96.235-8076.zip`).

## ساخت مجدد از سورس

پیش‌نیازها: JDK 17 (javac) و Android Build-Tools 34 + platform-34 (فقط `android.jar`).

```bash
# مسیرها را در ابتدای اسکریپت مطابق سیستم خودتان اصلاح کنید
bash scripts/build_apk.sh
```

خط ساخت: `aapt2 compile/link` → `javac` → `d8` → `zipalign` → `keytool` → `apksigner sign`.

## تغییر آدرس سرور

ثابت `BASE_URL` در `src/com/towermarket/app/MainActivity.java` را ویرایش کنید و دوباره بسازید.
ترافیک HTTP ساده در مانیفست با `usesCleartextTraffic="true"` مجاز شده است؛
وقتی HTTPS روی سرور فعال شد، همان آدرس https را در `BASE_URL` بگذارید.

## ساختار

```
AndroidManifest.xml              مجوزها، اکتیویتی و تنظیمات
src/.../MainActivity.java        اکتیویتی اصلی (WebView + صفحهٔ خطا)
res/values/strings.xml           نام اپ
res/mipmap-*/ic_launcher.png     آیکون لانچر در ۵ تراکم
icon-512.png                     نسخهٔ اصلی آیکون
scripts/build_apk.sh             اسکریپت ساخت (در ریشهٔ مخزن: scripts/)
scripts/make_apk_icon.py         تولید آیکون (در ریشهٔ مخزن: scripts/)
```
