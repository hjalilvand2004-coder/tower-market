#!/usr/bin/env python3
"""Check extracted text for corruption and map chapter start pages."""
import subprocess, re, sys

PDF = "/home/z/my-project/download/tm-doc/TowerMarket-Technical-Documentation-v1.12.pdf"

out = subprocess.run(["pdftotext", PDF, "-"], capture_output=True, text=True)
text = out.stdout
bad = text.count("\ufffd")
print("U+FFFD count:", bad)
if bad:
    for m in re.finditer(".{40}\ufffd.{40}", text):
        print("CTX:", m.group(0))

chapters = [
    "معرفی و نمای کلی سامانه", "پشتهٔ فناوری", "احراز هویت، نقش‌ها و کنترل دسترسی",
    "ماژول‌های کارکردی", "مدل داده و مهاجرت‌ها", "لایهٔ API و قراردادها",
    "الزامات امنیتی", "استقرار و بسته‌های انتشار", "تاریخچهٔ نسخه‌ها",
    "آزمون، کیفیت و عملیات دوره‌ای", "فهرست مطالب",
]
pages = text.split("\f")
print("total pages:", len(pages))
for ch in chapters:
    for i, p in enumerate(pages, 1):
        if ch in p:
            print(f"p{i}: {ch}")
            break
    else:
        print(f"MISSING: {ch}")
# tail of last page
last = [p for p in pages if p.strip()]
print("--- last page head:", last[-1][:120].replace("\n", " "))
