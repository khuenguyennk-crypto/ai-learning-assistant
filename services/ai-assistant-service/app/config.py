from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./assistant.db"
    openai_api_key: str = ""
    default_chat_model: str = "gpt-5-mini"
    allowed_chat_models: str = "gpt-5-mini,gpt-5"
    chat_reasoning_effort: str = "low"
    chat_memory_limit: int = 10
    retrieval_top_k: int = 8
    
    learning_service_url: str = "http://learning-service:8000"
    knowledge_service_url: str = "http://knowledge-service:8000"

    @property
    def models(self) -> list[str]:
        return [m.strip() for m in self.allowed_chat_models.split(",") if m.strip()]


settings = Settings()
