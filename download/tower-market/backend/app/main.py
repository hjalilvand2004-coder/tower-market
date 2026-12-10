"""نقطهٔ ورود FastAPI — بازار خصوصی ساکنان برج."""
import asyncio
import contextlib
import os
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.db import init_db
from app.core.errors import register_error_handlers


class SPAStaticFiles(StaticFiles):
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
        return response


def find_frontend_dist() -> str | None:
    """محل فایل‌های ساخته‌شدهٔ فرانت — برای نسخهٔ پرتیبل و داکر."""
    candidates: list[str | None] = [
        os.environ.get("FRONTEND_DIST"),
        os.path.join(os.getcwd(), "frontend_dist"),
        os.path.join(os.getcwd(), "frontend", "dist"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)))), "frontend", "dist"),
    ]
    if getattr(sys, "frozen", False):  # PyInstaller
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        candidates.append(os.path.join(base, "frontend_dist"))
        candidates.append(os.path.join(os.path.dirname(sys.executable), "frontend_dist"))
    for c in candidates:
        if c and os.path.exists(os.path.join(c, "index.html")):
            return c
    return None


def create_app() -> FastAPI:
    s = get_settings()
    if s.environment == "production" and (s.auto_seed_demo or s.otp_dev_mode):
        raise RuntimeError(
            "پیکربندی ناامن رد شد: در محیط تولید، AUTO_SEED_DEMO و otp_dev_mode "
            "(ورود آزمایشی و نمایش OTP) باید غیرفعال باشند — سند نیازمندی‌ها بند ۸")
    s = get_settings()
    app = FastAPI(
        title=s.app_name,
        description="بازار خصوصی ساکنان برج متصل به سامانهٔ مدیریت زنجیرهٔ تأمین",
        version="1.13.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=s.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*", "Idempotency-Key"],
    )
    register_error_handlers(app)
    app.include_router(api_router, prefix=s.api_prefix)

    # پوشهٔ دیتابیس sqlite تضمین شود (برای نسخهٔ پرتیبل که مسیر نسبی دارد)
    if s.database_url.startswith("sqlite:///"):
        db_path = s.database_url.replace("sqlite:///", "", 1)
        parent = os.path.dirname(db_path)
        if parent and not parent.startswith("/") and not parent[1:2] == ":":
            os.makedirs(parent, exist_ok=True)

    init_db()

    upload_dir = os.path.join(os.getcwd(), s.upload_dir)
    os.makedirs(upload_dir, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=upload_dir), name="uploads")

    # فرانت ساخته‌شده (نسخهٔ پرتیبل/داکر) از همین سرویس داده می‌شود
    frontend_dist = find_frontend_dist()
    if frontend_dist:
        app.mount("/", SPAStaticFiles(directory=frontend_dist, html=True), name="frontend")

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        if s.auto_seed_demo:
            from app.seed import seed
            seed()  # idempotent — فقط بار اول دمو می‌سازد
        stop = asyncio.Event()
        task = asyncio.create_task(_background_jobs(stop))
        yield
        stop.set()
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    app.router.lifespan_context = lifespan
    return app


async def _background_jobs(stop: asyncio.Event) -> None:
    """jobهای دوره‌ای درون‌فرآیندی: انقضای سفارش‌ها و صف Outbox.

    در مقیاس بالا: جایگزین با Celery Beat (همان توابع سرویس از کرون صدا زده می‌شود).
    """
    from app.core.db import SessionLocal
    from app.services import charge_service, integration_service, order_service

    loop = asyncio.get_running_loop()
    while not stop.is_set():
        try:
            await asyncio.wait_for(stop.wait(), timeout=60)
        except asyncio.TimeoutError:
            pass
        if stop.is_set():
            break
        db = SessionLocal()
        try:
            def _run() -> None:
                order_service.expire_unpaid_orders(db)
                integration_service.dispatch_outbox(db)
                charge_service.auto_generate_due(db)  # تولید خودکار شارژ ماهانهٔ برج‌ها (v1.11)
                db.commit()
            await loop.run_in_executor(None, _run)
        except Exception:  # noqa: BLE001 — خطای job نباید فرآیند را بیندازد
            import traceback
            traceback.print_exc()
            db.rollback()
        finally:
            db.close()


app = create_app()
