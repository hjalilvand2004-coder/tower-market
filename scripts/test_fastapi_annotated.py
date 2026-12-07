"""تست سریع: آیا Annotated + Depends با default=None همچنان dependency را اجرا می‌کند؟"""
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient


def get_user() -> dict:
    return {"id": 42, "name": "test"}


CurrentUser = Annotated[dict, Depends(get_user)]


app = FastAPI()


@app.get("/t1")
def t1(user: CurrentUser = None):  # noqa: RUF013
    return {"user": user}


client = TestClient(app)
r = client.get("/t1")
print(r.status_code, r.json())
