from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./knowledge.db"
    openai_api_key: str = ""
    openai_embedding_model: str = "text-embedding-3-large"
    faiss_dir: Path = Path("./data/faiss_docs")

    chunk_size: int = 1200
    chunk_overlap: int = 200
    embed_batch_size: int = 64

    # Hybrid search: mỗi nhánh (từ khóa / ngữ nghĩa) lấy `candidates` đoạn, gộp bằng RRF rồi giữ `final_k` đoạn
    candidates: int = 20
    final_k: int = 8
    rrf_k: int = 60


settings = Settings()
