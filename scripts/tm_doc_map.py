#!/usr/bin/env python3
"""Map chapter start pages with RTL-normalized keywords."""
import subprocess, re

PDF = "/home/z/my-project/download/tm-doc/TowerMarket-Technical-Documentation-v1.12.pdf"
out = subprocess.run(["pdftotext", PDF, "-"], capture_output=True, text=True)
pages = out.stdout.split("\f")

def norm(s):
    s = re.sub(r"[\u200c\u0654\u064b-\u0652\u0670]", "", s)  # ZWNJ, hamza, harakat
    return re.sub(r"\s+", "", s)

chapters = {
    "معرفی و نمای کلی": ["معرفیونمای کلی", "معرفیونمایکلی"],
    "پشتهٔ فناوری": ["پشته", "پشتهفناوری"],
    "احراز هویت": ["احرازهویت"],
    "ماژول‌های کارکردی": ["ماژولهایکارکردی", "ماژولهایکارکردی"],
    "مدل داده": ["مدلداده"],
    "API": ["لایهAPI", "لایهAPIو", "قراردادها"],
    "الزامات امنیتی": ["الزاماتامنیتی"],
    "استقرار": ["استقراروبستههای", "استقراروبستههایانتشار"],
    "تاریخچه": ["تاریخچهنسخهها", "تاریخچهنسخهها"],
    "آزمون": ["آزمونکیفیت", "آزمونکیفیتو"],
    "فهرست": ["فهرستمطالب"],
}
found = {}
for name, keys in chapters.items():
    for i, p in enumerate(pages, 1):
        np = norm(p)
        if any(norm(k) in np for k in keys):
            found[name] = i
            break
for k, v in found.items():
    print(f"pdf p{v} -> body {v-2}: {k}")
print("pages:", len([p for p in pages if p.strip()]))
