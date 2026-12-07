"""قرارداد تأمین‌کنندهٔ زنجیرهٔ تأمین — هر سامانهٔ خارجی این رابط را پیاده می‌کند.

قرارداد کامل REST در docs/integration-contract.md مستند شده است.
"""
from abc import ABC, abstractmethod

from sqlalchemy.orm import Session


class SupplyChainProvider(ABC):
    name: str = "base"

    @abstractmethod
    def fetch_catalog(self, db: Session) -> list[dict]:
        """دریافت کاتالوگ: [{external_product_id, title, category, unit, base_price_rials, available_qty, lead_time_hours, payload}]"""

    @abstractmethod
    def fetch_stock(self, db: Session, external_product_id: str) -> dict:
        """دریافت موجودی قابل تخصیص: {available_qty, lead_time_hours, base_price_rials}"""

    @abstractmethod
    def reserve(self, db: Session, external_product_id: str, qty: int, idempotency_key: str) -> str:
        """رزرو موجودی؛ خروجی: شناسهٔ رزرو در سامانهٔ خارجی. عدم موفقیت → Exception."""

    @abstractmethod
    def release(self, db: Session, external_ref: str) -> None:
        """آزادسازی رزرو."""

    @abstractmethod
    def create_supply_request(self, db: Session, external_product_id: str, qty: int,
                              internal_ref: str, idempotency_key: str) -> str:
        """ایجاد درخواست تأمین؛ خروجی: شناسهٔ درخواست در سامانهٔ خارجی."""

    @abstractmethod
    def get_supply_status(self, db: Session, external_ref: str) -> str:
        """وضعیت تأمین: pending | confirmed | shipped | delivered | failed"""


class ProviderError(Exception):
    pass
