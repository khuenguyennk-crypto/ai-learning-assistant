"""
Lưu / xóa / nạp vector FAISS. Mỗi tài liệu có 1 thư mục riêng: <FAISS_DIR>/doc_<id>/
=> đọc lại tài liệu chỉ cần xóa thư mục cũ rồi tạo mới, không ảnh hưởng tài liệu khác.
"""

import shutil
import threading

from langchain_community.vectorstores import FAISS
from langchain_community.vectorstores.utils import DistanceStrategy

from ..config import settings
from ..embeddings import get_embeddings

_cache = {}  # doc_id -> (mtime của index.faiss, FAISS đã nạp)
_lock = threading.Lock()


def doc_dir(doc_id):
    return settings.faiss_dir / f"doc_{doc_id}"


def delete_document_vectors(doc_id):
    with _lock:
        _cache.pop(doc_id, None)
    shutil.rmtree(doc_dir(doc_id), ignore_errors=True)


def save_document_vectors(doc_id, texts, vectors, metadatas):
    """Tạo FAISS từ vector đã tính sẵn, ghi ra thư mục tạm rồi đổi tên (tránh để lại index hỏng)."""
    store = FAISS.from_embeddings(
        text_embeddings=list(zip(texts, vectors)),
        embedding=get_embeddings(),
        metadatas=metadatas,
        distance_strategy=DistanceStrategy.COSINE,
    )
    final, tmp = doc_dir(doc_id), settings.faiss_dir / f"doc_{doc_id}.tmp"
    settings.faiss_dir.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(tmp, ignore_errors=True)
    store.save_local(str(tmp))
    delete_document_vectors(doc_id)
    tmp.replace(final)


def load_document_store(doc_id):
    """Nạp FAISS của 1 tài liệu (có cache, tự nạp lại khi file index đổi)."""
    index_file = doc_dir(doc_id) / "index.faiss"
    if not index_file.exists():
        return None
    mtime = index_file.stat().st_mtime_ns
    with _lock:
        cached = _cache.get(doc_id)
        if cached and cached[0] == mtime:
            return cached[1]
    store = FAISS.load_local(
        str(doc_dir(doc_id)),
        get_embeddings(),
        allow_dangerous_deserialization=True,  # an toàn: index do chính service này tạo
        distance_strategy=DistanceStrategy.COSINE,
    )
    with _lock:
        _cache[doc_id] = (mtime, store)
    return store
