from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    owner_id: int
    title: str
    original_name: str
    file_type: str
    file_size: int
    status: str
    progress: int
    error_message: str
    uploaded_at: datetime
    processed_at: datetime | None = None
