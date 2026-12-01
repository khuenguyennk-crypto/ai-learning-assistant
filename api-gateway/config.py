from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    jwt_secret: str = "change-me"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    auth_service_url: str = "http://auth-service:8000"
    learning_service_url: str = "http://learning-service:8000"
    document_service_url: str = "http://document-service:8000"
    knowledge_service_url: str = "http://knowledge-service:8000"
    assistant_service_url: str = "http://ai-assistant-service:8000"

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
