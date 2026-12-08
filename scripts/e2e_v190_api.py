#!/usr/bin/env python3
"""e2e کامل نسخهٔ ۱٫۹ روی سرور زندهٔ 8076 — اعتبار، ارتقا، نظرسنجی با محرمانگی ناشناس."""
import json
import urllib.request

BASE = "http://127.0.0.1:8076/api/v1"


def call(method, path, body=None, token=None):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}


def login(phone):
    _, r1 = call("POST", "/auth/otp/request", {"phone": phone})
    code = r1["dev_code"]
    _, r2 = call("POST", "/auth/otp/verify", {"phone": phone, "code": code})
    return r2["access_token"]


# ورود
admin = login("09120000001")
seller = login("09120000002")
buyer = login("09120000003")

# بازار فعال از عضویت‌ها
_, mem = call("GET", "/me/memberships", token=buyer)
mid = [m for m in mem["items"] if m["status"] == "active"][0]["market_id"]
print("market:", mid)

# ۱. اعتبار چندبعدی فروشنده
s, rep = call("GET", f"/markets/{mid}/me/reputation", token=seller)
sales = [d for d in rep["dimensions"] if d["dimension"] == "sales_performance"][0]
print(f"[1] reputation {s} — sales score={sales['score']} status={sales['status']} "
      f"factors={len(sales['factors'])} exclusions={len(sales['exclusions'])} badges={len(sales['badges'])}")

# ۲. مسیر ارتقا فروشنده (سطح تأییدشده در seed)
s, prog = call("GET", f"/markets/{mid}/me/progression", token=seller)
print(f"[2] progression {s} — level={prog['level']} next={prog['next_level']} "
      f"criteria_all_pass={prog['next_criteria']['all_pass'] if prog['next_criteria'] else None}")

# درخواست ارتقا
s, app = call("POST", f"/markets/{mid}/me/progression/apply",
              {"target_level": "experienced", "motivation_note": "سابقهٔ فروش منظم"}, token=seller)
print(f"[2b] apply {s} — status={app.get('status')} all_pass={app.get('criteria_check', {}).get('all_pass')}")

# ۳. نظرسنجی ناشناس — مدیر می‌سازد و باز می‌کند
s, sv = call("POST", f"/markets/{mid}/surveys", {
    "kind": "consultative",
    "title": "نظرسنجی e2e: بهبود نان شب",
    "purpose": "سنجش نظر",
    "description": "نتیجهٔ این نظرسنجی الزام‌آور نیست و برای برنامه‌ریزی مدیریت برج است.",
    "confidentiality": "anonymous",
    "questions": [
        {"qtype": "single_choice", "prompt": "اولویت بعدی؟",
         "options": [{"key": "a", "label": "نظافت"}, {"key": "b", "label": "تنوع"}],
         "allow_no_opinion": True},
    ],
}, token=admin)
sid = sv["id"]
s, opened = call("POST", f"/markets/{mid}/surveys/{sid}/open?hours=48", token=admin)
print(f"[3] survey {s} — status={opened['status']}")
s, det = call("GET", f"/markets/{mid}/surveys/{sid}", token=buyer)
qid = det["questions"][0]["id"]
s, res0 = call("GET", f"/markets/{mid}/surveys/{sid}/results", token=buyer)
print(f"[3b] results-before-publish {s} — hidden={res0['results_hidden']} eligible={res0['eligible']}")

s, v = call("POST", f"/markets/{mid}/surveys/{sid}/vote",
            {"answers": [{"question_id": qid, "answer": {"choice": "a"}}]}, token=buyer)
print(f"[3c] vote {s} — token={'دارد' if v.get('voter_token') else 'ندارد'} edit={v.get('edit_allowed')}")
s, dup = call("POST", f"/markets/{mid}/surveys/{sid}/vote",
              {"answers": [{"question_id": qid, "answer": {"choice": "b"}}]}, token=buyer)
print(f"[3d] duplicate-vote {s} (انتظار 409)")

# ویرایش با توکن ناشناس
s, ed = call("PUT", f"/markets/{mid}/surveys/{sid}/vote",
             {"answers": [{"question_id": qid, "answer": {"choice": "b"}}],
              "voter_token": v["voter_token"]}, token=buyer)
print(f"[3e] anonymous-edit {s} (انتظار 200)")

# مشاهدهٔ فردی ناشناس باید ممنوع باشد
from urllib.parse import quote
s, spy = call("GET", f"/markets/{mid}/admin/surveys/{sid}/responses?reason={quote('بررسی شکایت')}", token=admin)
print(f"[3f] anonymous-spy {s} (انتظار 403)")

# مشارکت جمعی → رویداد اعتبار
s, rep2 = call("GET", f"/markets/{mid}/me/reputation", token=buyer)
part = [d for d in rep2["dimensions"] if d["dimension"] == "collective_participation"][0]
print(f"[4] participation {s} — sample={part['sample_count']} status={part['status']}")

# انتشار نتیجه + اقدام پس از نظرسنجی
s, _ = call("POST", f"/markets/{mid}/surveys/{sid}/publish-results?approve_texts=true", token=admin)
s, res1 = call("GET", f"/markets/{mid}/surveys/{sid}/results", token=buyer)
small = res1.get("small_group_suppressed")
print(f"[5] publish {s} — participation={res1['participation_percent']}% suppressed={small}")
s, fu = call("PUT", f"/markets/{mid}/surveys/{sid}/followup",
             {"status": "pilot", "summary": "اجرای آزمایشی سرویس نظافت برای یک ماه با گزارش هزینه", "timeline_note": "۱ ماه"}, token=admin)
print(f"[5b] followup {s} — status={fu.get('status')}")

# ۶. ایزولاسیون: فروشنده برج دیگر رأی نمی‌دهد (بازار دیگر وجود ندارد در دمو؛ کنترل توکن نامعتبر)
s, _x = call("GET", f"/markets/{mid}/me/reputation")
print(f"[6] unauth {s} (انتظار 401)")

print("\nE2E DONE ✓")
