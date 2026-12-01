"""Xác thực JWT tại Gateway. Các service phía sau chỉ tin header X-User-Id do Gateway gắn."""

import jwt
from fastapi import Header, HTTPException

from config import settings


def require_user(authorization: str | None = Header(default=None)) -> int:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Bạn chưa đăng nhập.")
    token = authorization[7:].strip()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        return int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập đã hết hạn, hãy đăng nhập lại.")
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Token không hợp lệ.")
