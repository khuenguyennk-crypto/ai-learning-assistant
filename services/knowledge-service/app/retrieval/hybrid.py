"""
HYBRID SEARCH = Từ khóa (BM25) + Ngữ nghĩa (FAISS), gộp bằng Reciprocal Rank Fusion (RRF).

  - Ngữ nghĩa giỏi hiểu ý câu hỏi nhưng hay trượt với ngày tháng, số liệu, tên riêng.
  - Từ khóa bắt chính xác các chi tiết đó nhưng không hiểu diễn đạt khác.
  - Đoạn nào xuất hiện ở cả hai danh sách (hoặc xếp cao ở một danh sách) sẽ được đẩy lên đầu.

Cùng thuật toán với chatbot.py (CANDIDATES=20, FINAL_K=8, RRF_K=60).
"""

import threading

from ..config import settings
from ..vector_store import doc_dir, load_document_store
from .keyword import BM25Index
from .semantic import semantic_search

_corpus_cache = {}  # tuple((doc_id, mtime)...) -> (danh sách đoạn, BM25Index)
_lock = threading.Lock()


def _chunk_key(chunk):
    return (chunk.metadata["doc_id"], chunk.metadata["page"], chunk.page_content)


def _corpus(doc_ids):
    """Toàn bộ đoạn văn của các tài liệu + chỉ mục BM25 (có cache, tự làm mới khi tài liệu đổi)."""
    signature = tuple(sorted(
        (i, (doc_dir(i) / "index.faiss").stat().st_mtime_ns)
        for i in doc_ids if (doc_dir(i) / "index.faiss").exists()
    ))
    with _lock:
        cached = _corpus_cache.get(signature)
    if cached:
        return cached

    chunks = []
    for doc_id, _mtime in signature:
        store = load_document_store(doc_id)
        if store is not None:
            chunks.extend(store.docstore._dict.values())
    corpus = (chunks, BM25Index([c.page_content for c in chunks]))

    with _lock:
        if len(_corpus_cache) > 32:  # tránh phình bộ nhớ
            _corpus_cache.clear()
        _corpus_cache[signature] = corpus
    return corpus


def hybrid_search(doc_ids, query, k=None):
    """Trả về [(đoạn văn langchain, điểm RRF)] tốt nhất, giảm dần."""
    k = k or settings.final_k
    pool = settings.candidates

    chunks, bm25 = _corpus(doc_ids)
    keyword_hits = [chunks[i] for i, _score in bm25.search(query, pool)]
    semantic_hits = semantic_search(doc_ids, query, pool)

    scores, by_key = {}, {}
    for hits in (semantic_hits, keyword_hits):
        for rank, chunk in enumerate(hits, start=1):
            key = _chunk_key(chunk)
            by_key[key] = chunk
            scores[key] = scores.get(key, 0.0) + 1.0 / (settings.rrf_k + rank)

    ranked = sorted(scores, key=scores.get, reverse=True)[:k]
    return [(by_key[key], scores[key]) for key in ranked]
