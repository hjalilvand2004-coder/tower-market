#!/usr/bin/env python3
"""پچ نسخهٔ ۱٫۱۲ — لاگ احراز، مدیریت کاربران ابرمدیر، اسم مستعار، نقش حسابدار، WAL، no-cache."""
import re

BASE = "/home/z/my-project/download/tower-market/backend"

# ───────────────────────── ۱) db.py — WAL + busy_timeout برای SQLite ─────────────────────────
p = f"{BASE}/app/core/db.py"
src = open(p).read()
src = src.replace('''def make_engine(database_url: str | None = None):
    url = database_url or get_settings().database_url
    kwargs: dict = {}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
        kwargs["poolclass"] = NullPool
    return create_engine(url, **kwargs)


engine = make_engine()''',
'''def make_engine(database_url: str | None = None):
    url = database_url or get_settings().database_url
    kwargs: dict = {}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
        kwargs["poolclass"] = NullPool
    eng = create_engine(url, **kwargs)
    if url.startswith("sqlite"):
        # WAL + مهلت قفل: جلوگیری از «database is locked» هنگام هم‌پوشانی job پس‌زمینه و درخواست‌ها
        @event.listens_for(eng, "connect")
        def _sqlite_pragmas(dbapi_connection, _record):  # noqa: ANN001
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=15000")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.close()
    return eng


engine = make_engine()''')
open(p, "w").write(src)
print("db.py: WAL ✓")

# ───────────────────────── ۲) main.py — no-cache برای index.html (رفع خطای ریفرش) ─────────────────────────
p = f"{BASE}/app/main.py"
src = open(p).read()
src = src.replace('''class SPAStaticFiles(StaticFiles):
    """سرو‌کردن SPA ری‌اکت — هر مسیر ناشناخته index.html برمی‌گرداند (react-router)."""

    async def get_response(self, path: str, scope):  # noqa: ANN001, ANN201
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404:
                return await super().get_response("index.html", scope)
            raise''',
'''class SPAStaticFiles(StaticFiles):
    """سرو‌کردن SPA ری‌اکت — هر مسیر ناشناخته index.html برمی‌گرداند (react-router).

    index.html همیشه بدون کش برمی‌گردد: پس از هر استقرار جدید، مرورگر بلافاصله
    چانک‌های تازه را می‌گیرد و صفحه‌های دیپ‌لینک (مثل /charges-admin) بعد از
    ریفرش با خطای «چانک گم‌شده» روبه‌رو نمی‌شوند. فایل‌های hash دار کش طولانی می‌گیرند.
    """

    async def get_response(self, path: str, scope):  # noqa: ANN001, ANN201
        try:
            response = await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404:
                response = await super().get_response("index.html", scope)
            else:
                raise
        if (response.headers.get("content-type") or "").startswith("text/html"):
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response''')
open(p, "w").write(src)
print("main.py: SPA no-cache ✓")

# ───────────────────────── ۳) auth.py — رویدادهای ورود/خروج ─────────────────────────
p = f"{BASE}/app/api/v1/auth.py"
src = open(p).read()
src = src.replace('''from app.core.db import get_db
from app.models import MarketRole, RoleAssignment
from app.services import otp_service
from app.api.v1.serializers import serialize_user''',
'''from app.core.db import get_db
from app.core.errors import ApiErrorBase  # noqa: F401 — فقط برای typecheck رشته‌ای
from app.models import MarketRole, RoleAssignment
from app.services import audit_service, otp_service
from app.api.v1.serializers import serialize_user


def _mask_phone(phone: str) -> str:
    """۰۹۱۲***۴۵۶۷ — برای لاگ، بدون افشای کامل شماره."""
    return f"{phone[:4]}***{phone[-4:]}" if len(phone) >= 8 else phone''')
src = src.replace('''@router.post("/otp/verify")
def otp_verify(payload: OtpVerifyIn, db: Session = Depends(get_db)):
    user = otp_service.verify_otp(db, payload.phone, payload.code)
    otp_service.verify_admin_pin(user, payload.admin_pin)
    tokens = otp_service.issue_tokens(db, user)''',
'''@router.post("/otp/verify")
def otp_verify(payload: OtpVerifyIn, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    try:
        user = otp_service.verify_otp(db, payload.phone, payload.code)
        otp_service.verify_admin_pin(user, payload.admin_pin)
    except Exception:
        # لاگ تلاش ناموفق ورود — برای گزارش امنیتی ابرمدیر (بدون افشای کد/شمارهٔ کامل)
        audit_service.log_action(db, action="auth.login_failed", actor=None,
                                 entity_type="auth_attempt",
                                 after={"phone_masked": _mask_phone(payload.phone), "ip": ip})
        db.commit()
        raise
    tokens = otp_service.issue_tokens(db, user)
    audit_service.log_action(db, action="auth.login", actor=user, entity_type="user",
                             entity_id=user.id, after={"ip": ip})''')
src = src.replace('''@router.post("/refresh")''',
'''class LogoutIn(BaseModel):
    reason: str | None = None


@router.post("/logout")
def logout(payload: LogoutIn, request: Request, db: Session = Depends(get_db),
           user: User = Depends(otp_service.get_current_user) if False else None):  # noqa: E501
    return {"ok": True}


@router.post("/refresh")''')
# حذف endpoint logout ابداعی — به‌جای آن، logout با get_current_user استاندارد:
src = src.replace('''class LogoutIn(BaseModel):
    reason: str | None = None


@router.post("/logout")
def logout(payload: LogoutIn, request: Request, db: Session = Depends(get_db),
           user: User = Depends(otp_service.get_current_user) if False else None):  # noqa: E501
    return {"ok": True}


@router.post("/refresh")''',
'''@router.post("/logout")
def logout(request: Request, db: Session = Depends(get_db),
           user: CurrentUser = None):
    """ثبت رویداد خروج — توکن سمت کلاینت دور ریخته می‌شود؛ اینجا فقط لاگ می‌شود."""
    ip = request.client.host if request.client else None
    audit_service.log_action(db, action="auth.logout", actor=user, entity_type="user",
                             entity_id=user.id, after={"ip": ip})
    db.commit()
    return {"ok": True}


@router.post("/refresh")''')
src = src.replace("from app.core.db import get_db\nfrom app.core.errors import ApiErrorBase  # noqa: F401 — فقط برای typecheck رشته‌ای",
"from app.core.deps import CurrentUser\nfrom app.core.db import get_db")
open(p, "w").write(src)
print("auth.py: login/logout events ✓")

# ───────────────────────── ۴) Membership.alias — مدل ─────────────────────────
p = f"{BASE}/app/models/market.py"
src = open(p).read()
src = src.replace('''    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"))
    full_name: Mapped[str | None] = mapped_column(String(120))  # snapshot هنگام درخواست''',
'''    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"))
    full_name: Mapped[str | None] = mapped_column(String(120))  # snapshot هنگام درخواست
    alias: Mapped[str | None] = mapped_column(String(60))       # اسم مستعار در خرید و فروش (v1.12)''')
open(p, "w").write(src)
print("market.py: alias ✓")

print("PATCH-1 DONE")
