"""Embedding model (OpenAI) - dùng chung cho lúc đánh chỉ mục và lúc tìm kiếm."""

from functools import lru_cache

from langchain_openai import OpenAIEmbeddings

from ..config import settings


@lru_cache(maxsize=1)
def get_embeddings() -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        api_key=settings.openai_api_key or None,
    )
