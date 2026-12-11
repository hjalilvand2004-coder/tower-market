#!/usr/bin/env python3
"""Stamp Persian page numbers on Tower Market doc: skip cover(1) and dark ending(16)."""
import io
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

SRC = "/home/z/my-project/download/tm-doc/TowerMarket-Technical-Documentation-v1.12.pdf"
pdfmetrics.registerFont(TTFont("Vazir", "/home/z/my-project/download/tm-doc/fonts/Vazirmatn-Medium.ttf"))
FA = ["۰","۱","۲","۳","۴","۵","۶","۷","۸","۹"]
def fa(n): return "".join(FA[int(c)] for c in str(n))

reader = PdfReader(SRC)
w = float(reader.pages[0].mediabox.width)
h = float(reader.pages[0].mediabox.height)
print("page size pts:", w, h)

writer = PdfWriter()
body_no = 0
for i, page in enumerate(reader.pages, 1):
    if i == 1 or i == 2 or i == len(reader.pages):  # cover + TOC + dark ending: no number
        writer.add_page(page)
        continue
    body_no += 1
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(w, h))
    c.setFont("Vazir", 10)
    c.setFillColorRGB(0.50, 0.53, 0.54)  # text-muted
    c.drawCentredString(w / 2, 14, fa(body_no))
    c.save()
    buf.seek(0)
    overlay = PdfReader(buf).pages[0]
    page.merge_page(overlay)
    writer.add_page(page)

writer.add_metadata({
    "/Title": "مستند فنی سامانهٔ بازار برج — نسخهٔ ۱٫۱۲",
    "/Author": "Z.ai",
    "/Creator": "Tower Market Dev Team",
    "/Subject": "مشخصات فنی، کارکردها و قابلیت‌های سامانهٔ بازار خصوصی ساکنان برج",
})
with open(SRC, "wb") as f:
    writer.write(f)
print("stamped pages 3..", len(reader.pages) - 1, "as body 1..", body_no)
