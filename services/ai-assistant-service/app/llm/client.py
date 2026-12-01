"""Khởi tạo LLM (OpenAI qua LangChain) và tiện ích đọc kết quả stream."""

from langchain_openai import ChatOpenAI

from ..config import settings

MISSING_KEY_MESSAGE = "Chưa cấu hình OPENAI_API_KEY trong file .env."


def get_llm(model: str, effort: str | None = None) -> ChatOpenAI:
    kwargs = {"model": model, "api_key": settings.openai_api_key or None}
    effort = settings.chat_reasoning_effort if effort is None else effort
    if effort:
        kwargs["reasoning_effort"] = effort
    return ChatOpenAI(**kwargs)


def text_of(chunk) -> str:
    """Lấy phần chữ của 1 chunk stream (content có thể là str hoặc list block)."""
    content = chunk.content
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


def friendly_error(exc: Exception) -> str:
    if isinstance(exc, RuntimeError):
        return str(exc)
    name = exc.__class__.__name__
    if name == "AuthenticationError":
        return "OPENAI_API_KEY không hợp lệ."
    if name in ("RateLimitError", "APIConnectionError", "APITimeoutError"):
        return "Không kết nối được OpenAI (hết hạn mức hoặc lỗi mạng). Hãy thử lại sau."
    return "Không thể tạo câu trả lời lúc này."
