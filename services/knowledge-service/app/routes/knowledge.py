from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import vector_store
from ..config import settings
from ..database import get_db
from ..deps import current_user_id
from ..indexing import run_indexing
from ..models import KnowledgeDocument
from ..retrieval import hybrid_search
from ..schemas import (IndexRequest, KnowledgeDocumentOut, SearchHit, SearchRequest, SearchResponse)

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])


# ------------------------------------------------------------------
# API nội bộ (document-service gọi, KHÔNG được Gateway công khai)
# ------------------------------------------------------------------
@router.post("/documents", response_model=KnowledgeDocumentOut, status_code=202,
             summary="[Nội bộ] Đưa tài liệu vào kho tri thức (chunk -> embedding -> FAISS, chạy nền)")
def index_document(body: IndexRequest, background: BackgroundTasks, db: Session = Depends(get_db)):
    row = db.get(KnowledgeDocument, body.doc_id)
    if row is None:
        row = KnowledgeDocument(doc_id=body.doc_id)
        db.add(row)
    row.subject_id, row.owner_id = body.subject_id, body.owner_id
    row.title, row.source = body.title, body.source
    row.status, row.progress, row.chunk_count, row.error_message = "PROCESSING", 0, 0, ""
    db.commit()
    db.refresh(row)
    background.add_task(run_indexing, body)
    return row


@router.get("/documents/{doc_id}", response_model=KnowledgeDocumentOut,
            summary="[Nội bộ] Trạng thái / tiến trình đánh chỉ mục của một tài liệu")
def get_indexing_status(doc_id: int, db: Session = Depends(get_db)):
    row = db.get(KnowledgeDocument, doc_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Tài liệu chưa có trong kho tri thức.")
    return row


@router.delete("/documents/{doc_id}", status_code=204,
               summary="[Nội bộ] Xóa tài liệu khỏi kho tri thức (xóa cả vector)")
def delete_from_knowledge(doc_id: int, db: Session = Depends(get_db)):
    vector_store.delete_document_vectors(doc_id)
    row = db.get(KnowledgeDocument, doc_id)
    if row is not None:
        db.delete(row)
        db.commit()


# ------------------------------------------------------------------
# API công khai qua Gateway (có X-User-Id => chỉ thấy tri thức của chính mình)
# ------------------------------------------------------------------
@router.get("/documents", response_model=list[KnowledgeDocumentOut],
            summary="Các tài liệu trong kho tri thức của tôi")
def list_knowledge_documents(
    subject_id: int | None = Query(default=None),
    user_id: int = Depends(current_user_id),
    db: Session = Depends(get_db),
):
    stmt = select(KnowledgeDocument).where(KnowledgeDocument.owner_id == user_id)
    if subject_id is not None:
        stmt = stmt.where(KnowledgeDocument.subject_id == subject_id)
    return db.scalars(stmt.order_by(KnowledgeDocument.doc_id)).all()


@router.post("/search", response_model=SearchResponse,
             summary="Tìm đoạn văn liên quan trong một môn học (Hybrid: BM25 + ngữ nghĩa, gộp RRF)")
def search(body: SearchRequest, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    doc_ids = list(db.scalars(
        select(KnowledgeDocument.doc_id).where(
            KnowledgeDocument.subject_id == body.subject_id,
            KnowledgeDocument.owner_id == user_id,
            KnowledgeDocument.status == "COMPLETED",
        )
    ))
    if not doc_ids:
        return SearchResponse(indexed_documents=0, hits=[])
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="Chưa cấu hình OPENAI_API_KEY trong file .env.")

    hits = []
    for chunk, score in hybrid_search(doc_ids, body.query, body.top_k):
        meta = chunk.metadata
        hits.append(SearchHit(
            doc_id=meta["doc_id"],
            title=meta["title"],
            source=meta.get("source", ""),
            page=meta["page"],
            page_end=meta.get("page_end", meta["page"]),
            page_label=meta.get("page_label", "trang"),
            text=chunk.page_content,
            score=round(score, 5),
        ))
    return SearchResponse(indexed_documents=len(doc_ids), hits=hits)
