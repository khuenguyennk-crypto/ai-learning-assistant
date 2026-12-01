"""Kết nối CSDL riêng của service (SQLAlchemy 2.0 + PostgreSQL)."""

import logging
import time

from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

logger = logging.getLogger(__name__)

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Dependency: mỗi request một session, đóng khi xong."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(retries: int = 30, delay: float = 2.0) -> None:
    """Tạo bảng nếu chưa có. Thử lại vài lần phòng khi PostgreSQL chưa sẵn sàng."""
    from . import models  # noqa: F401  (nạp model để Base biết các bảng)

    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError:
            logger.warning("CSDL chưa sẵn sàng (lần %s/%s), thử lại sau %ss", attempt, retries, delay)
            time.sleep(delay)
    raise RuntimeError("Không kết nối được CSDL.")
