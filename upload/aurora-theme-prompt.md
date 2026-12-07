# پرامپت اعمالِ تمِ «Aurora Premium» در سایر سامانه‌ها

این سند شامل دو بخش است:
1. **راهنمای طراحی** — برای انسان/برنامه‌نویس (توکن‌ها، ساختار HTML، قواعد کامپوننت‌ها).
2. **پرامپت آمادهٔ کپی** — برای چسباندن در هوش مصنوعی (مثل ChatGPT/Claude/Cursor) تا تمِ این سامانه را در یک سامانهٔ دیگر پیاده کند (شب + روز).

فایلِ CSS کاملِ این تم در کنار این سند قرار دارد: **`aurora-theme.css`**.

---

## بخش ۱ — DNA طراحی (زبان بصری)

| ویژگی | مقدار |
|---|---|
| سبک | **Glassmorphism** (شیشه‌ای) + گرادیانِ Aurora |
| حالت پیش‌فرض | **شب** (تیره، پس‌زمینهٔ بنفشِ عمیق) |
| حالت دوم | **روز** (روشن، خاکستریِ آبی‌رنگ) — با همان توکن‌ها |
| فونت | **Vazirmatn** (RTL، فارسی) |
| جهت | راست‌چین (`dir="rtl"`) |
| شعاع گوشه | بزرگ و نرم (۱۲/۱۸/۲۴ px) |
| سایه‌ها | درخششِ بنفش (`shadow-glow`) + سایهٔ کارت نرم |
| حرکت | انتقال نرم `cubic-bezier(0.4,0,0.2,1)` + هالهٔ متحرک در صفحهٔ ورود |
| اکسنت | گرادیان بنفش→صورتی (`#a78bfa → #f472b6`) |

---

## بخش ۲ — توکن‌ها (دقیق)

### حالت شب (پیش‌فرض — `:root`)
```css
--bg-deep:#050514; --bg-1:#0f0c29; --bg-2:#1a1342;
--glass-bg:rgba(255,255,255,.06); --glass-border:rgba(255,255,255,.12); --glass-strong:rgba(255,255,255,.10);
--text-1:#f8fafc; --text-2:#cbd5e1; --text-3:#94a3b8;
--accent:#a78bfa; --accent-2:#f472b6; --accent-3:#38bdf8;
--success:#34d399; --warning:#fbbf24; --danger:#f87171;
--radius-xl:24px; --radius-lg:18px; --radius-md:12px; --radius-sm:8px;
--shadow-glow:0 8px 32px rgba(167,139,250,.30); --shadow-card:0 8px 24px rgba(0,0,0,.30);
--transition:.3s cubic-bezier(.4,0,.2,1);
--font:'Vazirmatn','Vazir','Tahoma',sans-serif;
```

### حالت روز (`html.light-theme` یا `html[data-theme="light"]`)
```css
--bg-deep:#eef2f7; --bg-1:#e2e8f0; --bg-2:#cbd5e1;
--glass-bg:rgba(15,23,42,.04); --glass-border:rgba(15,23,42,.12); --glass-strong:rgba(15,23,42,.07);
--text-1:#0f172a; --text-2:#334155; --text-3:#64748b;
--accent:#7c3aed; --accent-2:#db2777; --accent-3:#0284c7;
--success:#059669; --warning:#d97706; --danger:#dc2626;
--shadow-glow:0 8px 32px rgba(124,58,237,.15); --shadow-card:0 8px 24px rgba(15,23,42,.08);
body{background:linear-gradient(180deg,#f8fafc,#eef2f7);}
sidebar,input,select,textarea{background:#fff;color:#0f172a;border-color:rgba(15,23,42,.15);}
```

---

## بخش ۳ — ساختار HTML لازم

```html
<!DOCTYPE html>
<html lang="fa" dir="rtl" class=""> <!-- class="light-theme" برای حالت روز -->
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css" rel="stylesheet">
  <link rel="stylesheet" href="aurora-theme.css">
  <!-- جلوگیری از پرش رنگ: تم را قبل از رندر اعمال کن -->
  <script>
    (function(){try{var t=localStorage.getItem('theme');
      if(t==='light')document.documentElement.classList.add('light-theme');
    }catch(e){}})();
  </script>
</head>
<body>
  <!-- ... محتوا ... -->
  <!-- دکمهٔ تغییر تم -->
  <button class="theme-toggle" onclick="toggleTheme()">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg>
    <span>تغییر تم</span>
  </button>
  <script>
    function toggleTheme(){
      var h=document.documentElement, isLight=h.classList.toggle('light-theme');
      try{localStorage.setItem('theme', isLight?'light':'dark');}catch(e){}
    }
  </script>
</body>
</html>
```

---

## بخش ۴ — قواعد کامپوننت‌ها (خلاصه)

- **کارت‌ها** (`div.card`): پس‌زمینهٔ شیشه‌ای (`var(--glass-bg)` + `backdrop-filter:blur(20px)`), حاشیهٔ نازک شیشه‌ای, گوشهٔ ۱۸px, سایهٔ `--shadow-card`. کارت‌های آماری نوارِ گرادیانی ۳px در بالا + درخشش روی hover.
- **دکمه‌ها**: `.btn-primary` گرادیان بنفش→صورتی + سایهٔ درخشان + `translateY(-2px)` روی hover. `.btn-ghost` شیشه‌ای با حاشیه. `.btn-danger` گرادیان قرمز.
- **ورودی‌ها** (`.form-input/.form-select`): پس‌زمینهٔ `--glass-strong`, حاشیهٔ شیشه‌ای, گوشهٔ ۱۲px, روی focus حاشیهٔ بنفش + هالهٔ `0 0 0 4px rgba(167,139,250,.15)`.
- **جداول** (`table.table`): بدون حاشیهٔ بیرونی, خطوط افقی نازک شیشه‌ای, th کم‌رنگ uppercase, hover سطر با `--glass-strong`.
- **نشان‌ها** (`span.badge`): پاشیدهٔ رنگ با شفافیتِ همان رنگ + متنِ همان رنگ (`badge-success/warning/danger/info/primary`).
- **هشدارها** (`div.alert`): پاشیدهٔ رنگ با شفافیت + حاشیهٔ همان رنگ.
- **سایدبار**: چسبیده به بالا, پس‌زمینهٔ نیمه‌شفاف تیره + blur, لینک فعال = گرادیان بنفش→صورتی + درخشش.
- **عنوان‌های برجسته** (مثل login-title): متن با گرادیان بنفش→صورتی و `background-clip:text` (متنِ گرادیانی شفاف).
- **صفحهٔ ورود**: دو هالهٔ بزرگِ blur‌شدهٔ بنفش/صورتی با انیمیشنِ شناور پشتِ کارت.
- **تایم‌لاین**: خطِ عمودی گرادیانی + نقاطِ درخشان بنفش.

---

## بخش ۵ — پرامپتِ آمادهٔ کپی (برای هوش مصنوعی)

> متن زیر را کپی کرده و به هوش مصنوعی بده (به‌همراه فایل `aurora-theme.css`):

---

می‌خواهم رابط کاربریِ سامانهٔ [نام/توضیح سامانه] را به تمی به‌نام **«Aurora Premium»** بازطراحی کنی. این تم یک زبان بصری **شیشه‌ای (glassmorphism) + گرادیانِ Aurora** است که **حالت شب** پیش‌فرض و **حالت روز** قابل‌تغییر دارد و **راست‌چین (RTL/فارسی)** است.

لطفاً طبق قواعد زیر عمل کن:

**۱) پایه و توکن‌ها**
- فونت: `Vazirmatn` (از CDN: `https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css`).
- `<html lang="fa" dir="rtl">` و `<meta name="viewport" content="width=device-width, initial-scale=1.0">`.
- از فایل `aurora-theme.css` (که در کنار این پرامپت است) استفاده کن یا همان توکن‌ها را عیناً بازتولید کن.
- تم شب = پیش‌فرض؛ تم روز با افزودن `class="light-theme"` به `<html>` (یا `data-theme="light"`) فعال می‌شود. هیچ رنگی را هاردکد نکن — همیشه از توکن‌های CSS (`--accent`, `--glass-bg`, `--text-1` و …) استفاده کن تا هر دو حالت به‌درستی کار کنند.

**۲) توکن‌های اصلی (عیناً)**
- شب: پس‌زمینهٔ `#050514/#0f0c29/#1a1342`, شیشه `rgba(255,255,255,.06~.12)`, متن `#f8fafc/#cbd5e1/#94a3b8`, اکسنت `#a78bfa→#f472b6` (گرادیان), فیروزه‌ای `#38bdf8`.
- روز: پس‌زمینهٔ `#eef2f7/#e2e8f0/#cbd5e1`, شیشه `rgba(15,23,42,.04~.12)`, متن `#0f172a/#334155/#64748b`, اکسنت `#7c3aed→#db2777`, فیروزه‌ای `#0284c7`.
- شعاع گوشه: ۸/۱۲/۱۸/۲۴px. سایهٔ درخشان: `0 8px 32px rgba(167,139,250,.30)`. انتقال: `.3s cubic-bezier(.4,0,.2,1)`.

**۳) کامپوننت‌ها (طبق ساختار `aurora-theme.css`)**
- **کارت**: پس‌زمینهٔ شیشه‌ای + `backdrop-filter:blur(20px)`, حاشیهٔ نازک شیشه‌ای, گوشهٔ ۱۸px, سایهٔ نرم. کارت آماری: نوار گرادیانی ۳px بالای کارت + درخشش روی hover.
- **دکمهٔ اصلی**: گرادیان بنفش→صورتی, متن سفید, سایهٔ درخشان, روی hover `translateY(-2px)` و سایهٔ قوی‌تر. دکمهٔ ghost = شیشه‌ای با حاشیه.
- **ورودی/سلکت**: پس‌زمینهٔ شیشه‌ای قوی‌تر, گوشهٔ ۱۲px, روی focus حاشیهٔ بنفش + هالهٔ `0 0 0 4px rgba(167,139,250,.15)`.
- **جدول**: بدون حاشیهٔ بیرونی, خطوط افقی نازک شیشه‌ای, سرستون کم‌رنگ uppercase, hover سطر با شیشهٔ قوی.
- **نشان (badge) و هشدار (alert)**: هر رنگ با شفافیتِ خودش به‌عنوان پاشیده + متنِ همان رنگ.
- **سایدبار**: چسبیده, نیمه‌شفاف + blur, لینک فعال = گرادیان بنفش→صورتی + درخشش.
- **عنوان‌های برجسته**: متن با گرادیان بنفش→صورتی (`background-clip:text`, متنِ شفاف).
- **صفحهٔ ورود**: کارتِ شیشه‌ای با blur قوی + دو هالهٔ بزرگِ blur‌شدهٔ بنفش/صورتی با انیمیشن شناور پشت کارت.

**۴) تغییر تم (شب/روز)**
- دکمهٔ `.theme-toggle` که کلاس `light-theme` را روی `<html>` تاگل کند و انتخاب را در `localStorage.setItem('theme', ...)` ذخیره کند.
- اسکریپتِ no-flash در `<head>` (قبل از رندر) تم ذخیره‌شده را اعمال کند تا از پرش رنگ جلوگیری شود.

**۵) ریسپانسیو**
- روی ≤۱۰۲۴px: سایدبار به بالای محتوا می‌رود, گریدهای آماری به ۲ ستون, گریدهای ۲/۳ ستونه به ۱ ستون.
- روی ≤۶۴۰px: padding محتوا کم, آماری به ۱ ستون, فونت جدول کوچک‌تر.

**۶) خروجی**
- کدِ HTML/CSS/JS تمیز و قابل‌استفاده تولید کن. اگر فریمورکی مشخص است (مثل React/Vue/خامس), طبق همان بنویس. توکن‌ها را هاردکد نکن. مطمئن شو هر دو حالت شب و روز درست رندر می‌شوند و چیزی در حالت روشن ناخوانا (مثلاً متن سفید روی سفید) نمی‌شود.

---

## چک‌لیست نهایی تطابق
- [ ] `dir="rtl"` و فونت Vazirmatn اعمال شده.
- [ ] توکن‌های CSS تعریف شده و هیچ رنگی هاردکد نیست.
- [ ] حالت شب (پیش‌فرض) و حالت روز (`light-theme`) هر دو درست هستند.
- [ ] کارت‌ها/دکمه‌ها/ورودی‌ها/جداول شیشه‌ای و با گرادیانِ Aurora.
- [ ] دکمهٔ تغییر تم + ذخیره در localStorage + no-flash script.
- [ ] ریسپانسیو در ≤۱۰۲۴ و ≤۶۴۰.
