from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base

STATUS_PENDING = "PENDING"        # đã upload, chưa đọc
STATUS_PROCESSING = "PROCESSING"  # đang parse + đánh chỉ mục
STATUS_COMPLETED = "COMPLETED"    # đã sẵn sàng cho chatbot
STATUS_FAILED = "FAILED"


class Document(Base):
    """Tài liệu học tập. subject_id / owner_id tham chiếu logic sang learning-service / auth-service."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(index=True)
    owner_id: Mapped[int] = mapped_column(index=True)
    title: Mapped[str] = mapped_column(String(255))
    original_name: Mapped[str] = mapped_column(String(255))
    file_type: Mapped[str] = mapped_column(String(10))
    file_size: Mapped[int] = mapped_column(BigInteger, default=0)
    stored_path: Mapped[str] = mapped_column(String(500))  # đường dẫn tương đối trong STORAGE_DIR
    status: Mapped[str] = mapped_column(String(20), default=STATUS_PENDING)
    progress: Mapped[int] = mapped_column(default=0)
    error_message: Mapped[str] = mapped_column(Text, default="")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
