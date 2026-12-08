# تولید آیکون لانچر بازار برج — گرادیان بنفش/صورتی + برج سفید
from PIL import Image, ImageDraw
import os

W = 512
RAD = 96

def rounded_gradient():
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    grad = Image.new("RGBA", (W, W))
    top, bottom = (27, 16, 56, 255), (96, 30, 110, 255)  # #1B1038 -> #601E6E
    px = grad.load()
    for y in range(W):
        t = y / (W - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(4))
        for x in range(W):
            px[x, y] = c
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, W - 1], RAD, fill=255)
    img.paste(grad, (0, 0), mask)
    return img

img = rounded_gradient()
d = ImageDraw.Draw(img)

# هالهٔ صورتی آرورا در گوشهٔ بالا-چپ (بیرون‌زدگی با کلیپ ماسک نداریم؛ داخل قاب می‌کشیم)
glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
for r in range(200, 0, -4):
    a = int(70 * (1 - r / 200))
    gd.ellipse([-r + 40, -r + 40, r + 40, r + 40], fill=(194, 73, 155, a))
mask = Image.new("L", (W, W), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, W - 1], RAD, fill=255)
img.paste(glow, (0, 0), mask)
d = ImageDraw.Draw(img)

WHITE = (255, 255, 255, 255)
CYAN = (55, 220, 242, 255)

# برج اصلی (وسط): بدنه + بام + پنجره‌ها
bx0, bx1 = 216, 296   # عرض ۸۰
by0, by1 = 150, 372   # از بام تا زمین
d.rectangle([bx0, by0, bx1, by1], fill=WHITE)
d.rectangle([bx0 + 26, by0 - 34, bx1 - 26, by0], fill=WHITE)          # بخش بالایی باریک‌تر
d.line([256, by0 - 34, 256, by0 - 74], fill=WHITE, width=8)           # آنتن
d.ellipse([250, 86, 262, 98], fill=CYAN)                              # نوک آنتن

# پنجره‌های برج (سوراخ‌های بنفش)
win = (60, 30, 92, 255)
for row, y in enumerate(range(176, 356, 34)):
    if row == 0:
        continue
    for x in (232, 266):
        d.rectangle([x, y, x + 14, y + 20], fill=win)

# برج کوتاه کناری (چپ)
d.rectangle([150, 252, 206, 372], fill=(255, 255, 255, 235))
for y in range(272, 356, 30):
    d.rectangle([162, y, 176, y + 16], fill=win)
    d.rectangle([182, y, 196, y + 16], fill=win)

# برج کوتاه کناری (راست)
d.rectangle([306, 288, 362, 372], fill=(255, 255, 255, 235))
for y in range(306, 356, 30):
    d.rectangle([318, y, 332, y + 14], fill=win)

# خط زمین فیروزه‌ای
d.rounded_rectangle([128, 384, 384, 398], 7, fill=CYAN)

# خروجی‌ها به تفکیک تراکم: تراکم‌های داخل res + نسخهٔ اصلی ۵۱۲ بیرون از res (نامعتبر برای aapt2)
OUT = "/home/z/my-project/download/tower-mobile-android/res"
sizes = {"mipmap-mdpi": 48, "mipmap-hdpi": 72, "mipmap-xhdpi": 96,
         "mipmap-xxhdpi": 144, "mipmap-xxxhdpi": 192}
for folder, s in sizes.items():
    p = os.path.join(OUT, folder)
    os.makedirs(p, exist_ok=True)
    img.resize((s, s), Image.LANCZOS).save(os.path.join(p, "ic_launcher.png"))
img.save("/home/z/my-project/download/tower-mobile-android/icon-512.png")
print("icons done:", sizes, "+ icon-512.png")
