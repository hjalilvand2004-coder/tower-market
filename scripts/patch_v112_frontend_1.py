#!/usr/bin/env python3
"""بازطراحی لاگین v1.12 + انتقال ویجت‌ها به گوشهٔ پایین-چپ فیزیکی."""
P = "/home/z/my-project/download/tower-market/frontend/src/pages/auth/LoginPage.tsx"
src = open(P).read()
R = [
    # ۱) پالت متن — کاملاً پررنگ
    ("const TXT = 'rgba(248,250,252,0.88)'        // متن اصلی روی تیره — پررنگ",
     "const TXT = '#f8fafc'                          // متن اصلی — سفید کامل"),
    ("const TXT_SUB = 'rgba(226,232,240,0.78)'    // متن فرعی — خوانا و زنده",
     "const TXT_SUB = 'rgba(237,240,246,0.92)'      // متن فرعی — روشن و زنده (v1.12)"),
    # ۲) کارت — روشن‌تر و زنده‌تر
    ("p: { xs: 3.2, sm: 4.5 }, color: '#f8fafc',\n        bgcolor: 'rgba(255,255,255,0.055)', backdropFilter: 'blur(26px) saturate(1.5)',\n        WebkitBackdropFilter: 'blur(26px) saturate(1.5)',\n        border: '1px solid rgba(255,255,255,0.12)',\n        boxShadow: '0 40px 110px rgba(2,20,16,0.65), inset 0 1px 0 rgba(255,255,255,0.10)',",
     "p: { xs: 3.2, sm: 4.5 }, color: '#ffffff',\n        bgcolor: 'rgba(255,255,255,0.10)', backdropFilter: 'blur(30px) saturate(1.7)',\n        WebkitBackdropFilter: 'blur(30px) saturate(1.7)',\n        border: '1px solid rgba(255,255,255,0.20)',\n        boxShadow: '0 30px 90px rgba(2,10,35,0.55), 0 0 0 1px rgba(167,139,250,0.10), inset 0 1px 0 rgba(255,255,255,0.22)',"),
    # ۳) ورودی‌ها
    ("borderRadius: '16px', bgcolor: 'rgba(255,255,255,0.08)',\n      '&:hover': { bgcolor: 'rgba(255,255,255,0.12)' },\n      '&.Mui-focused': { bgcolor: 'rgba(255,255,255,0.12)', boxShadow: 'none' },\n      '& fieldset': { borderColor: 'rgba(255,255,255,0.26)' },",
     "borderRadius: '16px', bgcolor: 'rgba(255,255,255,0.13)',\n      '&:hover': { bgcolor: 'rgba(255,255,255,0.17)' },\n      '&.Mui-focused': { bgcolor: 'rgba(255,255,255,0.17)', boxShadow: 'none' },\n      '& fieldset': { borderColor: 'rgba(255,255,255,0.40)' },"),
    ("'& .MuiInputBase-input': { color: '#ffffff', fontSize: '1.05rem', fontWeight: 600 },",
     "'& .MuiInputBase-input': { color: '#ffffff', fontSize: '1.05rem', fontWeight: 700 },"),
    ("'& .MuiInputLabel-root': { color: TXT_SUB, fontWeight: 600 },",
     "'& .MuiInputLabel-root': { color: 'rgba(255,255,255,0.95)', fontWeight: 700 },"),
    # ۴) دکمهٔ disabled قابل‌مشاهده — دو جا (ادامه و ورود)
    ("'&.Mui-disabled': { background: 'rgba(255,255,255,0.07)', color: 'rgba(248,250,252,0.35)' },",
     "'&.Mui-disabled': { background: 'linear-gradient(135deg, rgba(139,92,246,0.35) 0%, rgba(217,70,239,0.25) 100%)', color: 'rgba(255,255,255,0.9)', boxShadow: 'none' },"),
    # ۵) نشان‌های اعتماد
    ("bgcolor: 'rgba(196,181,253,0.12)', border: '1px solid rgba(196,181,253,0.3)',\n                    '& svg': { fontSize: 17, color: MINT },",
     "bgcolor: 'rgba(196,181,253,0.20)', border: '1px solid rgba(196,181,253,0.55)',\n                    '& svg': { fontSize: 17, color: '#e9d5ff' },"),
    ('<Typography variant="caption" sx={{ color: TXT_SUB, fontSize: \'0.66rem\', fontWeight: 600, textAlign: \'center\' }}>',
     '<Typography variant="caption" sx={{ color: \'#ffffff\', fontSize: \'0.68rem\', fontWeight: 700, textAlign: \'center\' }}>'),
    # ۶) دکمهٔ APK + نسخه
    ("color: '#ffffff', borderColor: 'rgba(196,181,253,0.55)',\n                bgcolor: 'rgba(255,255,255,0.05)',",
     "color: '#ffffff', borderColor: 'rgba(196,181,253,0.8)',\n                bgcolor: 'rgba(196,181,253,0.14)',"),
    ("نصب نسخهٔ اندروید (APK v1.8.0)", "نصب نسخهٔ اندروید (APK v1.12.0)"),
    ("const APK_URL = 'https://github.com/hjalilvand2004-coder/tower-market/releases/download/v1.8.0/TowerMarket-Mobile-1.8.0.apk'",
     "const APK_URL = 'https://github.com/hjalilvand2004-coder/tower-market/releases/download/v1.12.0/TowerMarket-Mobile-1.12.0.apk'"),
    # ۷) چیپ نسخه
    ("px: 1.1, py: 0.3, borderRadius: 10, fontSize: '0.68rem', fontWeight: 700,\n            color: '#ffffff', bgcolor: 'rgba(167,139,250,0.25)', border: '1px solid rgba(196,181,253,0.5)',\n          }}>v1.8</Box>",
     "px: 1.1, py: 0.3, borderRadius: 10, fontSize: '0.68rem', fontWeight: 800,\n            color: '#ffffff', bgcolor: 'rgba(167,139,250,0.42)', border: '1px solid rgba(221,214,254,0.75)',\n          }}>v1.12</Box>"),
    # ۸) عنوان — سفید کامل
    ('''<Typography variant="h6" fontWeight={800} sx={{
                background: 'linear-gradient(135deg, #e9d5ff 0%, #f0abfc 55%, #fda4af 100%)',
                WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent',
              }}>سلام همسایه! 👋</Typography>''',
     '''<Typography variant="h6" fontWeight={900} sx={{ color: '#ffffff', textShadow: '0 2px 18px rgba(167,139,250,0.45)' }}>
                سلام همسایه! 👋</Typography>'''),
    # ۹) چیپ‌های دمو
    ("border: '1px solid rgba(255,255,255,0.14)', bgcolor: 'rgba(255,255,255,0.05)',\n                      borderRadius: '13px', px: 1.5, py: 0.85,",
     "border: '1px solid rgba(255,255,255,0.28)', bgcolor: 'rgba(255,255,255,0.10)',\n                      borderRadius: '13px', px: 1.5, py: 0.85,"),
    ('<Typography component="span" variant="caption" sx={{ color: \'#f8fafc\', fontWeight: 700, fontSize: \'0.72rem\' }}>',
     '<Typography component="span" variant="caption" sx={{ color: \'#ffffff\', fontWeight: 800, fontSize: \'0.73rem\' }}>'),
    # ۱۰) کد dev
    ("bgcolor: 'rgba(94,234,212,0.08)', border: '1px dashed rgba(167,139,250,0.4)',\n                  color: MINT, fontSize: '0.78rem', fontWeight: 700,",
     "bgcolor: 'rgba(94,234,212,0.14)', border: '1px dashed rgba(167,139,250,0.65)',\n                  color: '#d8fbf4', fontSize: '0.78rem', fontWeight: 800,"),
    # ۱۱) متن پایانی فرم
    ("display: 'block', textAlign: 'center', mt: 3, color: TXT_SUB, fontWeight: 500,",
     "display: 'block', textAlign: 'center', mt: 3, color: 'rgba(255,255,255,0.95)', fontWeight: 700,"),
]
miss = 0
for old, new in R:
    if old in src:
        src = src.replace(old, new)
    else:
        miss += 1
        print("MISS:", old[:70].replace("\n", "⏎"))
open(P, "w").write(src)
print(f"LoginPage restyled ({len(R)-miss}/{len(R)} applied)")

# ── ویجت‌ها — گوشهٔ پایین-چپ فیزیکی (insetInlineEnd در RTL = چپ؛ stylis flip نمی‌کند) ──
P2 = "/home/z/my-project/download/tower-market/frontend/src/components/AssistantWidget.tsx"
s2 = open(P2).read()
s2 = s2.replace("        position: 'fixed', bottom: 92, left: 20, zIndex: 2147483000,",
                "        position: 'fixed', bottom: 92, insetInlineEnd: 20, zIndex: 2147483000,")
s2 = s2.replace("          position: 'fixed', bottom: 20, left: 20, zIndex: 2147483000,",
                "          position: 'fixed', bottom: 20, insetInlineEnd: 20, zIndex: 2147483000,")
s2 = s2.replace("{/* دکمهٔ شناور پایین‌چپ */}",
                "{/* دکمهٔ شناور — گوشهٔ پایین-چپ فیزیکی (insetInlineEnd در RTL = چپ) */}")
open(P2, "w").write(s2)

P3 = "/home/z/my-project/download/tower-market/frontend/src/components/FloatingWidget.tsx"
s3 = open(P3).read()
s3 = s3.replace("    <Box sx={{ position: 'fixed', left: 16, bottom: 16, zIndex: (t) => t.zIndex.appBar + 2 }}>",
                "    <Box sx={{ position: 'fixed', insetInlineEnd: 16, bottom: 86, zIndex: (t) => t.zIndex.appBar + 2 }}>")
s3 = s3.replace("<Stack sx={{ position: 'absolute', left: 0, bottom: 64, gap: 1.2, alignItems: 'flex-start' }}>",
                "<Stack sx={{ position: 'absolute', insetInlineEnd: 0, bottom: 56, gap: 1.2, alignItems: 'flex-end' }}>")
s3 = s3.replace("          position: 'absolute', left: 0, bottom: 60, display: { xs: 'none', sm: 'block' },",
                "          position: 'absolute', insetInlineEnd: 0, bottom: 52, display: { xs: 'none', sm: 'block' },")
open(P3, "w").write(s3)
print("widgets → physical bottom-left ✓")
