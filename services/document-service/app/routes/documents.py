from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clients, storage
from ..config import settings
from ..database import get_db
from ..deps import current_user_id
from ..models import Document
from ..models.document import STATUS_PENDING, STATUS_PROCESSING
from ..processing.ingestion import mark_processing, run_ingestion
from ..schemas import DocumentOut
from ..storage.local import FileTooLarge

router = APIRouter(tags=["Documents"])


def _extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def _get_owned(db: Session, document_id: int, owner_id: int) -> Document:
    doc = db.scalar(select(Document).where(Document.id == document_id, Document.owner_id == owner_id))
    if doc is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu.")
    return doc


@router.post("/documents", response_model=DocumentOut, status_code=201,
             summary="Upload tài liệu (PDF, DOCX, TXT) vào một môn học")
def upload_document(
    subject_id: int = Form(...),
    title: str | None = Form(default=None),
    file: UploadFile = File(...),
    user_id: int = Depends(current_user_id),
    db: Session = Depends(get_db),
):
    clients.verify_subject(subject_id, user_id)

    original_name = (file.filename or "").strip()
    extension = _extension(original_name)
    if extension not in settings.allowed_types:
        allowed = ", ".join(t.upper() for t in sorted(settings.allowed_types))
        raise HTTPException(status_code=400, detail=f'Sai định dạng: "{original_name}" (chỉ chấp nhận {allowed}).')

    try:
        stored_path, size = storage.save_upload(file, subject_id, extension)
    except FileTooLarge:
        raise HTTPException(status_code=413, detail=f"Dung lượng tối đa là {settings.max_upload_size_mb}MB.")
    if size == 0:
        storage.delete_file(stored_path)
        raise HTTPException(status_code=400, detail="File rỗng.")

    doc = Document(
        subject_id=subject_id, owner_id=user_id,
        title=(title or "").strip() or original_name,
        original_name=original_name[:255], file_type=extension, file_size=size,
        stored_path=stored_path, status=STATUS_PENDING,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.get("/documents", response_model=list[DocumentOut], summary="Danh sách tài liệu của tôi")
def list_documents(
    subject_id: int | None = Query(default=None),
    user_id: int = Depends(current_user_id),
    db: Session = Depends(get_db),
):
    stmt = select(Document).where(Document.owner_id == user_id).order_by(Document.uploaded_at.desc())
    if subject_id is not None:
        stmt = stmt.where(Document.subject_id == subject_id)
    return db.scalars(stmt).all()


@router.get("/documents/{document_id}", response_model=DocumentOut, summary="Chi tiết / trạng thái tài liệu")
def get_document(document_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    return _get_owned(db, document_id, user_id)


@router.get("/documents/{document_id}/download", summary="Tải file gốc")
def download_document(document_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    doc = _get_owned(db, document_id, user_id)
    path = storage.absolute_path(doc.stored_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File không còn tồn tại trên server.")
    return FileResponse(path, filename=doc.original_name)


@router.post("/documents/{document_id}/process", response_model=DocumentOut, status_code=202,
             summary="Đọc tài liệu: parse -> chunk -> embedding -> FAISS (chạy nền)")
def process_document(document_id: int, background: BackgroundTasks, user_id: int = Depends(current_user_id),
                     db: Session = Depends(get_db)):
    doc = _get_owned(db, document_id, user_id)
    if doc.status == STATUS_PROCESSING:
        raise HTTPException(status_code=409, detail="Tài liệu đang được đọc, vui lòng đợi.")
    mark_processing(doc.id)
    background.add_task(run_ingestion, doc.id)
    db.refresh(doc)
    return doc


def _remove(db: Session, doc: Document) -> None:
    clients.delete_from_knowledge(doc.id)
    storage.delete_file(doc.stored_path)
    db.delete(doc)
    db.commit()


@router.delete("/documents/{document_id}", status_code=204, summary="Xóa tài liệu (kèm vector)")
def delete_document(document_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    _remove(db, _get_owned(db, document_id, user_id))


# ---- API nội bộ: learning-service gọi khi xóa môn học ----
@router.delete("/internal/subjects/{subject_id}/documents", status_code=204, tags=["Internal"],
               summary="[Nội bộ] Xóa toàn bộ tài liệu của một môn học")
def internal_delete_subject_documents(subject_id: int, owner_id: int = Query(...), db: Session = Depends(get_db)):
    docs = db.scalars(select(Document).where(Document.subject_id == subject_id, Document.owner_id == owner_id)).all()
    for doc in docs:
        _remove(db, doc)
