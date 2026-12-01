import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import current_user_id
from ..models import Subject
from ..schemas import SubjectCreate, SubjectOut, SubjectUpdate

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Subjects"])


def _get_owned(db: Session, subject_id: int, owner_id: int) -> Subject:
    subject = db.scalar(select(Subject).where(Subject.id == subject_id, Subject.owner_id == owner_id))
    if subject is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy môn học.")
    return subject


@router.get("/subjects", response_model=list[SubjectOut], summary="Danh sách môn học của tôi")
def list_subjects(
    search: str | None = Query(default=None, description="Tìm theo mã hoặc tên môn"),
    user_id: int = Depends(current_user_id),
    db: Session = Depends(get_db),
):
    stmt = select(Subject).where(Subject.owner_id == user_id).order_by(Subject.code)
    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where(or_(Subject.name.ilike(like), Subject.code.ilike(like)))
    return db.scalars(stmt).all()


@router.post("/subjects", response_model=SubjectOut, status_code=201, summary="Thêm môn học")
def create_subject(body: SubjectCreate, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    subject = Subject(owner_id=user_id, **body.model_dump())
    db.add(subject)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"Bạn đã có môn học với mã {body.code}.")
    db.refresh(subject)
    return subject


@router.get("/subjects/{subject_id}", response_model=SubjectOut, summary="Chi tiết môn học")
def get_subject(subject_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    return _get_owned(db, subject_id, user_id)


@router.put("/subjects/{subject_id}", response_model=SubjectOut, summary="Sửa môn học")
def update_subject(subject_id: int, body: SubjectUpdate, user_id: int = Depends(current_user_id),
                   db: Session = Depends(get_db)):
    subject = _get_owned(db, subject_id, user_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(subject, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Mã môn học này đã tồn tại.")
    db.refresh(subject)
    return subject


def _cascade_delete(subject_id: int, owner_id: int) -> None:
    """Xóa dữ liệu của môn học ở các service khác (tài liệu + vector, lịch sử chat)."""
    targets = {
        "document-service": f"{settings.document_service_url}/internal/subjects/{subject_id}/documents",
        "ai-assistant-service": f"{settings.assistant_service_url}/internal/subjects/{subject_id}/conversations",
    }
    for name, url in targets.items():
        try:
            httpx.delete(url, params={"owner_id": owner_id}, timeout=120).raise_for_status()
        except httpx.HTTPError:
            logger.exception("Xóa dữ liệu môn %s ở %s thất bại", subject_id, name)
            raise HTTPException(status_code=502, detail=f"Không xóa được dữ liệu liên quan ở {name}. Hãy thử lại.")


@router.delete("/subjects/{subject_id}", status_code=204, summary="Xóa môn học (kèm tài liệu và lịch sử chat)")
def delete_subject(subject_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    subject = _get_owned(db, subject_id, user_id)
    _cascade_delete(subject.id, user_id)
    db.delete(subject)
    db.commit()


# ---- API nội bộ: các service khác dùng để kiểm tra quyền sở hữu môn học (không qua Gateway) ----
@router.get("/internal/subjects/{subject_id}", response_model=SubjectOut, tags=["Internal"],
            summary="[Nội bộ] Kiểm tra môn học có thuộc owner_id không")
def internal_get_subject(subject_id: int, owner_id: int = Query(...), db: Session = Depends(get_db)):
    return _get_owned(db, subject_id, owner_id)
