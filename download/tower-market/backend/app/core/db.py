"""اتصال دیتابیس (SQLAlchemy 2.0، هم‌زمانsync) و نشست‌ها."""
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


def make_engine(database_url: str | None = None):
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


engine = make_engine()

if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _):  # noqa: ANN001
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA busy_timeout=30000")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def get_db():
    """FastAPI dependency: یک نشست در هر درخواست."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """فقط برای توسعه/تست: ساخت جداول بدون مهاجرت. در تولید از Alembic استفاده شود."""
    if get_settings().auto_create_tables:
        import app.models  # noqa: F401  (ثبت همهٔ مدل‌ها)
        Base.metadata.create_all(engine)
        # تعریف قابلیت‌های قابل تنظیم — idempotent (v1.16)
        from app.core.db import SessionLocal as _SL
        from app.services import feature_service as _fs
        _db = _SL()
        try:
            _fs.ensure_definitions(_db)
            _db.commit()
        finally:
            _db.close()
