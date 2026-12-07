"""Post-process footers per toc.md: map section footers, patch PAGE field
format switches (ROMAN / arabic), strip empty <w:pgNumType/>."""
import re, shutil, sys, zipfile, os

path = sys.argv[1]
tmp = path + ".tmp"

with zipfile.ZipFile(path) as z:
    names = z.namelist()
    files = {n: z.read(n) for n in names}

doc = files["word/document.xml"].decode("utf-8")

# 1) remove empty pgNumType (cover section)
doc = re.sub(r"<w:pgNumType/>", "", doc)

# 2) footerReference r:ids per sectPr, in document order
sect_footers = []
for sect in re.findall(r"<w:sectPr[ >].*?</w:sectPr>", doc, re.S):
    m = re.search(r'<w:footerReference[^>]*w:type="default"[^>]*r:id="(rId\d+)"', sect)
    sect_footers.append(m.group(1) if m else None)
rels = files["word/_rels/document.xml.rels"].decode("utf-8")
rid2file = dict(re.findall(r'Id="(rId\d+)"[^>]*Target="(footer\d+\.xml)"', rels))

# sectPr order: cover(None), front(roman), body(arabic) — cover has no footer
fmt_for_file = {}
non_null = [(i, rid) for i, rid in enumerate(sect_footers) if rid]
for idx, (_, rid) in enumerate(non_null):
    f = rid2file.get(rid)
    if f:
        fmt_for_file["word/" + f] = "ROMAN" if idx == 0 else "arabic"

for fname, fmt in fmt_for_file.items():
    xml = files[fname].decode("utf-8")
    xml = re.sub(
        r"(<w:instrText[^>]*>)\s*PAGE\s*(</w:instrText>)",
        rf"\1 PAGE \\* {fmt} \\* MERGEFORMAT \2",
        xml,
    )
    files[fname] = xml.encode("utf-8")
    print(f"patched {fname} -> {fmt}")

files["word/document.xml"] = doc.encode("utf-8")

with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
    for n, data in files.items():
        z.writestr(n, data)
shutil.move(tmp, path)
print("footer post-process done:", fmt_for_file)
