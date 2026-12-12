#!/usr/bin/env bash
# انتشار GitHub Release برای تگ v1.13.0 (در صورت نبود) + تأیید نهایی
# توکن از متغیر محیطی GH_TOKEN خوانده می‌شود؛ در فایل ذخیره نمی‌شود.
set -euo pipefail
REPO="hjalilvand2004-coder/tower-market"
API="https://api.github.com/repos/${REPO}"

if [[ -z "${GH_TOKEN:-}" ]]; then echo "ERROR: GH_TOKEN تنظیم نشده"; exit 1; fi

echo "=== ریلیزهای موجود ==="
EXISTING=$(curl -s -H "Authorization: Bearer ${GH_TOKEN}" "${API}/releases")
echo "${EXISTING}" | python3 -c '
import json,sys
d=json.load(sys.stdin)
if isinstance(d, dict): print("پاسخ API:", d.get("message","?")); exit(0)
print("تعداد:", len(d))
for r in d: print("-", r["tag_name"], "|", r["name"], "| draft:", r["draft"])
found = any(r["tag_name"]=="v1.13.0" for r in d)
print(">>> v1.13.0 موجود است" if found else ">>> v1.13.0 یافت نشد — باید ساخته شود")
raise SystemExit(0 if found else 1)
' && {
  echo ">>> ریلیز v1.13.0 موجود است؛ نیازی به ساخت نیست."
} || {
  echo ">>> ساخت ریلیز برای v1.13.0 ..."
  HTTP=$(curl -s -o /tmp/rel_out.json -w "%{http_code}" \
    -X POST -H "Authorization: Bearer ${GH_TOKEN}" \
    -H "Accept: application/vnd.github+json" \
    "${API}/releases" -d @/home/z/my-project/scripts/v113_release_notes.json)
  echo "HTTP status: ${HTTP}"
  python3 -c "import json;d=json.load(open('/tmp/rel_out.json'));print('نتیجه:', d.get('message') or f\"id={d.get('id')} tag={d.get('tag_name')} url={d.get('html_url')}\")"
}

echo "=== تأیید نهایی: latest release ==="
curl -s -H "Authorization: Bearer ${GH_TOKEN}" "${API}/releases/latest" | python3 -c '
import json,sys
d=json.load(sys.stdin)
print("tag:", d.get("tag_name"), "| name:", d.get("name"))
print("url:", d.get("html_url"))
print("target:", d.get("target_commitish","?")[:12])
'
