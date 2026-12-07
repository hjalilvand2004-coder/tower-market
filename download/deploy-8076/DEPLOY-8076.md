# راهنمای استقرار بازار برج روی سرور ۱۸۸٫۲۱۲٫۹۶٫۲۳۵ — پورت ۸۰۷۶

این بسته، نسخهٔ پرتیبل لینوکس (سرور FastAPI + فرانت‌اند ساخته‌شده) را همراه سرویس systemd دارد
تا سامانه روی آدرس **http://188.212.96.235:8076** در دسترس کلاینت‌ها باشد.

---

## گام ۰ — پیش‌نیازها

- سرور لینوکس x86_64 (Ubuntu/Debian/CentOS/Alibaba Linux) با دسترسی root یا sudo
- **هیچ نرم‌افزار اضافه‌ای لازم نیست** — Python و همهٔ وابستگی‌ها داخل باینری بسته شده‌اند
- پورت خروجی ۸۰۷۶ نباید اشغال باشد (`ss -tlnp | grep 8076`)

## گام ۱ — انتقال بسته به سرور

از کامپیوتر خودتان:

```bash
scp TowerMarket-Deploy-188.212.96.235-8076.zip root@188.212.96.235:/root/
ssh root@188.212.96.235
cd /root && unzip TowerMarket-Deploy-188.212.96.235-8076.zip && cd TowerMarket-Deploy-188.212.96.235-8076
```

## گام ۲ — نصب (یک دستور)

```bash
bash INSTALL-ON-YOUR-SERVER.sh
```

این اسکریپت به‌طور خودکار:
1. بسته را در `/opt/tower-market` کپی می‌کند
2. سرویس `systemd` با نام `tower-market` می‌سازد و فعال می‌کند (اجرای دائمی، ری‌استارت خودکار بعد از خرابی/بوت)
3. پورت ۸۰۷۶ را در firewalld یا ufw باز می‌کند
4. سلامت سرویس را با فراخوانی API بررسی می‌کند

## گام ۳ — باز کردن پورت در پنل ابری (مهم)

اگر سرور روی ابر است (Alibaba/آروان، AWS، لیارا و…)، در کنسول ابر
**Security Group / Firewall** یک قاعدهٔ ورودی بسازید:
`Protocol: TCP — Port: 8076 — Source: 0.0.0.0/0`

## گام ۴ — تأیید از بیرون

از هر کامپیوتری:

```bash
curl http://188.212.96.235:8076/api/v1/public/stats
```

پاسخ JSON مثل `{"markets":1,...}` یعنی سامانه بالا است؛ سپس در مرورگر:
`http://188.212.96.235:8076` — ورود آزمایشی نقش‌ها از صفحهٔ ورود.

## دستورهای بهره‌برداری

| کار | دستور |
|---|---|
| وضعیت سرویس | `systemctl status tower-market` |
| لاگ زنده | `journalctl -u tower-market -f` |
| ری‌استارت | `systemctl restart tower-market` |
| توقف | `systemctl stop tower-market` |

## به‌روزرسانی نسخه

```bash
systemctl stop tower-market
cp -r TowerMarket-Portable-Linux/. /opt/tower-market/   # بستهٔ جدید
systemctl start tower-market
```

پایگاه داده در `/opt/tower-market/data/` است و با جایگزینی بسته حفظ می‌شود
(فقط پوشهٔ `data` را از بستهٔ جدید پاک کنید تا دیتای قبلی نماند/مقدار اولیه نسازد).

## تغییر پورت یا غیرفعال‌کردن دادهٔ دمو

در `/etc/systemd/system/tower-market.service`:
- `Environment=PORT=8076` → پورت دلخواه
- `Environment=AUTO_SEED_DEMO=1` → برای حذف حساب‌های دمو این خط را بردارید و `data/tower.db` را پاک کنید

سپس `systemctl daemon-reload && systemctl restart tower-market`

## اجرای بدون systemd (سرورهای بدون systemd)

```bash
cd /opt/tower-market && PORT=8076 nohup ./tower-market-server > server.log 2>&1 &
```

## عیب‌یابی سریع

| نشانه | بررسی |
|---|---|
| صفحه باز نمی‌شود ولی curl داخل سرور جواب می‌دهد | پورت در گروه امنیتی ابر یا فایروال بسته است (گام ۳) |
| سرویس بالا نمی‌آید | `journalctl -u tower-market -n 50 --no-pager` |
| پورت اشغال است | `ss -tlnp | grep 8076` و آزادسازی یا تغییر `PORT` |

## یادداشت امنیتی

ترافیک فعلاً **HTTP ساده** است؛ برای HTTPS بعداً یک NginX جلوی سامانه با گواهی
(Let's Encrypt) بگذارید و دامنه متصل کنید. حساب‌های دمو و نمایش OTP در حالت توسعه
فقط برای راه‌اندازی اولیه است؛ قبل از بهره‌برداری واقعی `AUTO_SEED_DEMO` را بردارید.
