from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./document.db"
    storage_dir: Path = Path("./data/storage")
    learning_service_url: str = "http://learning-service:8000"
    knowledge_service_url: str = "http://knowledge-service:8000"
    max_upload_size_mb: int = 20
    allowed_document_types: str = "pdf,docx,txt"

    @property
    def allowed_types(self) -> set[str]:
        return {t.strip().lower() for t in self.allowed_document_types.split(",") if t.strip()}

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


settings = Settings()
