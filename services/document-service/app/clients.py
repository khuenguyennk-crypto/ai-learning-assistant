"""Gọi sang service khác (REST)."""

import httpx
from fastapi import HTTPException

from .config import settings


def verify_subject(subject_id: int, owner_id: int) -> dict:
    """Hỏi learning-service xem môn học có thuộc người dùng không."""
    try:
        response = httpx.get(
            f"{settings.learning_service_url}/internal/subjects/{subject_id}",
            params={"owner_id": owner_id},
            timeout=15,
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Không kết nối được learning-service.")
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="Không tìm thấy môn học.")
    response.raise_for_status()
    return response.json()


def delete_from_knowledge(document_id: int) -> None:
    """Xóa vector của tài liệu ở knowledge-service."""
    try:
        httpx.delete(f"{settings.knowledge_service_url}/knowledge/documents/{document_id}", timeout=60).raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Không xóa được vector ở knowledge-service. Hãy thử lại.")
