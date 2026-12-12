#!/usr/bin/env python3
"""شماره‌گذاری صفحات سند PDF با اعداد فارسی + فراداده — طبق طرح استاندارد:
جلد بدون شماره؛ بدنه از ۱ (صفحهٔ فیزیکی دوم)."""
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader, PdfWriter
import io

SRC = "/home/z/my-project/download/pdf-doc/tower-market-doc.pdf"
OUT = "/home/z/my-project/download/مستند-فنی-کارکردی-بازار-برج-v1.16.0.pdf"
FONT = "/home/z/my-project/download/pdf-doc/fonts/Vazirmatn-Medium.ttf"

pdfmetrics.registerFont(TTFont("Vazir", FONT))
reader = PdfReader(SRC)
w = float(reader.pages[0].mediabox.width)
h = float(reader.pages[0].mediabox.height)
FA = "۰۱۲۳۴۵۶۷۸۹"

def fa_num(n: int) -> str:
    return "".join(FA[int(d)] for d in str(n))

buf = io.BytesIO()
c = canvas.Canvas(buf, pagesize=(w, h))
for i in range(len(reader.pages)):
    if i == 0:
        c.showPage()  # جلد — بدون شماره
        continue
    c.setFont("Vazir", 10)
    c.setFillColorRGB(0.39, 0.34, 0.50)  # #63567f
    c.drawCentredString(w / 2, 18, fa_num(i))
    c.showPage()
c.save()
buf.seek(0)
overlay = PdfReader(buf)

writer = PdfWriter()
for i, page in enumerate(reader.pages):
    if i > 0:
        page.merge_page(overlay.pages[i])
    writer.add_page(page)

writer.add_metadata({
    "/Title": "مستند فنی و کارکردی سامانهٔ بازار برج — نسخهٔ ۱٫۱۶٫۰",
    "/Author": "تیم توسعهٔ بازار برج",
    "/Creator": "Z.ai",
    "/Subject": "معماری، نقش‌ها، قابلیت‌های کارکردی، امنیت، استقرار و تاریخچهٔ نسخه‌های بازار برج",
})
with open(OUT, "wb") as f:
    writer.write(f)
print("OK:", OUT, "| pages:", len(reader.pages))
