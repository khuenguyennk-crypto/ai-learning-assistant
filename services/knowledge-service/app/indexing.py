"""Tác vụ nền: chunking -> embedding -> lưu FAISS, cập nhật tiến trình (%) vào CSDL."""

import logging

from . import vector_store
from .chunking import split_document
from .config import settings
from .database import SessionLocal
from .embeddings import get_embeddings
from .models import KnowledgeDocument
from .schemas import IndexRequest

logger = logging.getLogger(__name__)

MISSING_KEY_MESSAGE = "Chưa cấu hình OPENAI_API_KEY trong file .env."


def _update(doc_id: int, **fields) -> None:
    with SessionLocal() as db:
        db.query(KnowledgeDocument).filter(KnowledgeDocument.doc_id == doc_id).update(fields)
        db.commit()


def _friendly_error(exc: Exception) -> str:
    if isinstance(exc, (ValueError, RuntimeError)):
        return str(exc)
    name = exc.__class__.__name__
    if name == "AuthenticationError":
        return "OPENAI_API_KEY không hợp lệ."
    if name in ("RateLimitError", "APIConnectionError", "APITimeoutError"):
        return "Không kết nối được OpenAI (hết hạn mức hoặc lỗi mạng). Hãy thử lại sau."
    return f"Không đánh chỉ mục được tài liệu ({name}): {str(exc)[:300]}"


def run_indexing(req: IndexRequest) -> None:
    try:
        if not settings.openai_api_key:
            raise RuntimeError(MISSING_KEY_MESSAGE)

        vector_store.delete_document_vectors(req.doc_id)  # đánh chỉ mục lại = bỏ vector cũ
        pages = [p.model_dump() for p in req.pages if p.text.strip()]
        texts, metadatas = split_document(
            pages,
            {"doc_id": req.doc_id, "subject_id": req.subject_id, "owner_id": req.owner_id,
             "title": req.title, "source": req.source},
            settings.chunk_size,
            settings.chunk_overlap,
        )
        if not texts:
            raise ValueError("Tài liệu không có nội dung chữ để đọc.")
        _update(req.doc_id, progress=10)

        embeddings = get_embeddings()
        vectors = []
        for start in range(0, len(texts), settings.embed_batch_size):
            vectors.extend(embeddings.embed_documents(texts[start:start + settings.embed_batch_size]))
            _update(req.doc_id, progress=10 + int(85 * len(vectors) / len(texts)))  # 10% -> 95%

        vector_store.save_document_vectors(req.doc_id, texts, vectors, metadatas)
        _update(req.doc_id, status="COMPLETED", progress=100, chunk_count=len(texts), error_message="")
    except Exception as exc:  # noqa: BLE001 - mọi lỗi đều phải báo về cho document-service
        logger.exception("Đánh chỉ mục tài liệu %s thất bại", req.doc_id)
        vector_store.delete_document_vectors(req.doc_id)
        _update(req.doc_id, status="FAILED", progress=0, chunk_count=0, error_message=_friendly_error(exc))
