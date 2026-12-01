"""
Tác vụ nền "đọc tài liệu":
  1. parse file -> các trang (document-service)
  2. gửi các trang sang knowledge-service để chunk + embedding + lưu FAISS
  3. theo dõi tiến trình của knowledge-service và cập nhật vào bảng documents
"""

import logging
import time
from datetime import datetime, timezone

import httpx

from ..config import settings
from ..database import SessionLocal
from ..models.document import STATUS_COMPLETED, STATUS_FAILED, STATUS_PROCESSING, Document
from ..storage import absolute_path
from .loaders import load_pages

logger = logging.getLogger(__name__)

POLL_INTERVAL = 1.0
MAX_WAIT_SECONDS = 30 * 60


def _update(document_id: int, **fields) -> None:
    with SessionLocal() as db:
        db.query(Document).filter(Document.id == document_id).update(fields)
        db.commit()


def _error_text(exc: Exception) -> str:
    if isinstance(exc, (ValueError, RuntimeError)):
        return str(exc)
    if isinstance(exc, httpx.HTTPError):
        return "Không kết nối được knowledge-service. Hãy thử lại sau."
    return f"Không đọc được tài liệu ({exc.__class__.__name__}): {str(exc)[:300]}"


def run_ingestion(document_id: int) -> None:
    kb = settings.knowledge_service_url
    try:
        with SessionLocal() as db:
            doc = db.get(Document, document_id)
            if doc is None:
                return
            info = {"id": doc.id, "subject_id": doc.subject_id, "owner_id": doc.owner_id, "title": doc.title,
                    "source": doc.original_name, "path": absolute_path(doc.stored_path), "type": doc.file_type}

        pages = load_pages(info["path"], info["type"])
        _update(document_id, progress=10)

        payload = {"doc_id": info["id"], "subject_id": info["subject_id"], "owner_id": info["owner_id"],
                   "title": info["title"], "source": info["source"], "pages": pages}
        httpx.post(f"{kb}/knowledge/documents", json=payload, timeout=60).raise_for_status()

        deadline = time.monotonic() + MAX_WAIT_SECONDS
        while True:
            time.sleep(POLL_INTERVAL)
            status = httpx.get(f"{kb}/knowledge/documents/{document_id}", timeout=30)
            status.raise_for_status()
            data = status.json()
            if data["status"] == "COMPLETED":
                break
            if data["status"] == "FAILED":
                raise RuntimeError(data.get("error_message") or "Đánh chỉ mục thất bại.")
            _update(document_id, progress=10 + int(data["progress"] * 0.9))
            if time.monotonic() > deadline:
                raise RuntimeError("Quá thời gian chờ đánh chỉ mục.")

        _update(document_id, status=STATUS_COMPLETED, progress=100, error_message="",
                processed_at=datetime.now(timezone.utc))
    except Exception as exc:  # noqa: BLE001
        logger.exception("Đọc tài liệu %s thất bại", document_id)
        try:
            httpx.delete(f"{kb}/knowledge/documents/{document_id}", timeout=30)
        except httpx.HTTPError:
            pass
        _update(document_id, status=STATUS_FAILED, progress=0, error_message=_error_text(exc))


def mark_processing(document_id: int) -> None:
    _update(document_id, status=STATUS_PROCESSING, progress=0, error_message="")
