from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PageIn(BaseModel):
    page: int = Field(ge=1)
    label: str = "trang"  # "trang" (PDF/DOCX có số trang) hoặc "phần" (TXT)
    text: str


class IndexRequest(BaseModel):
    doc_id: int
    subject_id: int
    owner_id: int
    title: str
    source: str = ""
    pages: list[PageIn] = Field(min_length=1)


class KnowledgeDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    doc_id: int
    subject_id: int
    owner_id: int
    title: str
    source: str
    status: str
    progress: int
    chunk_count: int
    error_message: str
    updated_at: datetime


class SearchRequest(BaseModel):
    subject_id: int
    query: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=8, ge=1, le=20)


class SearchHit(BaseModel):
    doc_id: int
    title: str
    source: str = ""
    page: int
    page_end: int
    page_label: str
    text: str
    score: float


class SearchResponse(BaseModel):
    indexed_documents: int  # số tài liệu đã đọc xong trong môn (0 => chưa có gì để tìm)
    hits: list[SearchHit]
