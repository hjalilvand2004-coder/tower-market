"""امنیت: JWT، هش کد/رمز (PBKDF2 با hashlib استاندارد)، امضای HMAC و کدهای تصادفی."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings

_PBKDF2_ITERATIONS = 50_000


def hash_secret(secret: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode(), salt.encode(), _PBKDF2_ITERATIONS)
    return f"{salt}${digest.hex()}"


def verify_secret(secret: str, stored: str) -> bool:
    try:
        salt, digest_hex = stored.split("$", 1)
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode(), salt.encode(), _PBKDF2_ITERATIONS)
    return hmac.compare_digest(digest.hex(), digest_hex)


def generate_numeric_code(length: int = 6) -> str:
    return "".join(secrets.choice("0123456789") for _ in range(length))


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def create_token(user_id: int, token_type: str, expires_delta: timedelta) -> str:
    s = get_settings()
    payload = {
        "sub": str(user_id),
        "typ": token_type,
        "iat": now_utc(),
        "exp": now_utc() + expires_delta,
        "jti": secrets.token_hex(8),
    }
    return jwt.encode(payload, s.secret_key, algorithm=s.jwt_algorithm)


def create_access_token(user_id: int) -> str:
    s = get_settings()
    return create_token(user_id, "access", timedelta(minutes=s.access_token_expire_minutes))


def create_refresh_token(user_id: int) -> str:
    s = get_settings()
    return create_token(user_id, "refresh", timedelta(days=s.refresh_token_expire_days))


def decode_token(token: str, expected_type: str) -> int:
    """توکن را اعتبارسنجی و user_id را برمی‌گرداند؛ در خطا jwt exceptions را raise می‌کند."""
    s = get_settings()
    payload = jwt.decode(token, s.secret_key, algorithms=[s.jwt_algorithm])
    if payload.get("typ") != expected_type:
        raise jwt.InvalidTokenError("token type mismatch")
    return int(payload["sub"])


def sign_hmac(body: bytes, key: str) -> str:
    return hmac.new(key.encode(), body, hashlib.sha256).hexdigest()


def verify_hmac(body: bytes, key: str, signature: str) -> bool:
    return hmac.compare_digest(sign_hmac(body, key), signature)
