from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./learning.db"
    document_service_url: str = "http://document-service:8000"
    assistant_service_url: str = "http://ai-assistant-service:8000"


settings = Settings()
