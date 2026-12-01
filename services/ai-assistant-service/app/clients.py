import httpx
from fastapi import HTTPException

from .config import settings


def get_subject(subject_id: int, user_id: int) -> dict:
    try:
        response = httpx.get(
            f"{settings.learning_service_url}/internal/subjects/{subject_id}",
            params={"owner_id": user_id},
            timeout=15,
        )
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Không kết nối được learning-service.")
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="Không tìm thấy môn học.")
    response.raise_for_status()
    return response.json()


MAX_SEARCH_QUERY_CHARS = 4000
def search_knowledge(subject_id: int, user_id: int, query: str, top_k: int) -> dict:
    query = query.strip()[:MAX_SEARCH_QUERY_CHARS]
    try:
        response = httpx.post(
            f"{settings.knowledge_service_url}/knowledge/search",
            json={"subject_id": subject_id, "query": query, "top_k": top_k},
            headers={"X-User-Id": str(user_id)},
            timeout=60,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        detail = ""
        try:
            detail = exc.response.json().get("detail", "")
        except ValueError:
            pass
        if not isinstance(detail, str):
            detail = ""
        raise RuntimeError(detail or "Server trả về lỗi khi tìm kiếm.")
    except httpx.HTTPError:
        raise RuntimeError("Không kết nối được server.")
    return response.json()
