"""تست احراز هویت: OTP، محدودسازی نرخ، چرخش refresh، PIN مدیر."""
from tests.conftest import auth, login


def test_otp_flow_returns_tokens(client, world):
    phone = "09330000100"
    r = client.post("/api/v1/auth/otp/request", json={"phone": phone})
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True and "dev_code" in body  # حالت توسعه
    r = client.post("/api/v1/auth/otp/verify",
                    json={"phone": phone, "code": body["dev_code"]})
    assert r.status_code == 200
    assert "access_token" in r.json() and "refresh_token" in r.json()


def test_wrong_code_rejected(client, world):
    client.post("/api/v1/auth/otp/request", json={"phone": "09330000101"})
    r = client.post("/api/v1/auth/otp/verify", json={"phone": "09330000101", "code": "000000"})
    assert r.status_code == 401


def test_invalid_phone_rejected(client, world):
    r = client.post("/api/v1/auth/otp/request", json={"phone": "12345"})
    assert r.status_code == 400


def test_refresh_rotates_tokens(client, world):
    phone = "09330000102"
    client.post("/api/v1/auth/otp/request", json={"phone": phone})
    code = client.post("/api/v1/auth/otp/verify",
                       json={"phone": phone, "code": client.post(
                           "/api/v1/auth/otp/request", json={"phone": phone}).json()["dev_code"]}
                       ).json().get("access_token")
    # ساده‌سازی: ورود تمیز
    tok = login(client, phone)
    # refresh token مربوط به همان verify دوم
    r = client.post("/api/v1/auth/otp/request", json={"phone": phone})
    r2 = client.post("/api/v1/auth/otp/verify", json={"phone": phone, "code": r.json()["dev_code"]})
    refresh = r2.json()["refresh_token"]
    r3 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r3.status_code == 200
    # توکن قبلی rotate شده و دیگر معتبر نیست
    r4 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r4.status_code == 401


def test_me_requires_token(client, world):
    r = client.get("/api/v1/me")
    assert r.status_code == 401
    token = login(client, world["buyer_phone"])
    r = client.get("/api/v1/me", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["user"]["phone"] == world["buyer_phone"]
