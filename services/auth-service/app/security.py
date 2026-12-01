"""Băm mật khẩu (bcrypt), tạo JWT, xác minh Google id_token."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from .config import settings


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], hashed.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, email: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def verify_google_token(token: str) -> dict | None:
    """Gọi Google để xác minh id_token. Trả về thông tin user hoặc None nếu token không hợp lệ."""
    client_id = settings.google_client_id.strip()
    if not client_id:
        raise RuntimeError("Chưa cấu hình GOOGLE_CLIENT_ID.")
    try:
        payload = id_token.verify_oauth2_token(
            token, google_requests.Request(), client_id, clock_skew_in_seconds=10
        )
    except ValueError:
        return None
    return {
        "google_id": payload["sub"],
        "email": payload["email"].lower(),
        "full_name": payload.get("name", ""),
        "avatar": payload.get("picture"),
        "email_verified": payload.get("email_verified", False),
    }
