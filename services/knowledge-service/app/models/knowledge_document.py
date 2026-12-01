from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class KnowledgeDocument(Base):
    """Danh mục các tài liệu đã (hoặc đang) được đưa vào kho tri thức.
    Các vector / đoạn văn (chunks) nằm trong FAISS (thư mục doc_<doc_id>), không nằm trong bảng này."""

    __tablename__ = "knowledge_documents"

    doc_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)  # = documents.id bên document-service
    subject_id: Mapped[int] = mapped_column(index=True)
    owner_id: Mapped[int] = mapped_column(index=True)
    title: Mapped[str] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(String(20), default="PROCESSING")  # PROCESSING | COMPLETED | FAILED
    progress: Mapped[int] = mapped_column(default=0)
    chunk_count: Mapped[int] = mapped_column(default=0)
    error_message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())
