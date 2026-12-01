from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./auth.db"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 60 * 24
    google_client_id: str = ""


settings = Settings()
