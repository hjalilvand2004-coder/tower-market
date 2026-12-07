"""خطاهای دامنه‌ای با پاسخ یکپارچه: {"error": {"code", "message", "details"}}"""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = 400
    code = "bad_request"
    message_fa = "درخواست نامعتبر است"

    def __init__(self, message: str | None = None, *, code: str | None = None,
                 details: dict | None = None, status_code: int | None = None):
        self.message = message or self.message_fa
        self.code = code or self.code
        self.details = details or {}
        if status_code:
            self.status_code = status_code
        super().__init__(self.message)


class ValidationError(AppError):
    status_code, code = 400, "validation_error"
    message_fa = "دادهٔ ورودی نامعتبر است"


class AuthError(AppError):
    status_code, code = 401, "unauthorized"
    message_fa = "احراز هویت لازم است"


class PermissionDenied(AppError):
    status_code, code = 403, "permission_denied"
    message_fa = "دسترسی مجاز نیست"


class NotFound(AppError):
    status_code, code = 404, "not_found"
    message_fa = "موردی یافت نشد"


class Conflict(AppError):
    status_code, code = 409, "conflict"
    message_fa = "تضاد در وضعیت فعلی"


class Gone(AppError):
    status_code, code = 410, "gone"
    message_fa = "مهلت این عملیات گذشته است"


class RateLimited(AppError):
    status_code, code = 429, "rate_limited"
    message_fa = "تعداد درخواست‌ها بیش از حد مجاز است؛ بعداً تلاش کنید"


class ServiceUnavailable(AppError):
    status_code, code = 503, "service_unavailable"
    message_fa = "سرویس خارجی در دسترس نیست"


def _payload(exc: AppError) -> dict:
    body = {"code": exc.code, "message": exc.message}
    if exc.details:
        body["details"] = exc.details
    return {"error": body}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status_code, content=_payload(exc))

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(x) for x in first.get("loc", []) if x != "body")
        return JSONResponse(
            status_code=422,
            content={"error": {
                "code": "validation_error",
                "message": f"ورودی نامعتبر: {loc}",
                "details": [{"loc": e.get("loc"), "msg": e.get("msg")} for e in exc.errors()],
            }},
        )

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):
        import traceback
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "internal_error", "message": "خطای داخلی سرور"}},
        )
