"""اجرای یک‌بارهٔ jobها از خط فرمان (برای cron/سرویس زمان‌بند در تولید).

مثال:  python -m app.jobs.run_once expire_orders
"""
import sys

from app.core.db import SessionLocal


def main() -> None:
    job = sys.argv[1] if len(sys.argv) > 1 else "all"
    db = SessionLocal()
    try:
        from app.services import integration_service, order_service
        if job in ("expire_orders", "all"):
            print("expired orders:", order_service.expire_unpaid_orders(db))
        if job in ("dispatch_outbox", "all"):
            print("outbox:", integration_service.dispatch_outbox(db))
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
