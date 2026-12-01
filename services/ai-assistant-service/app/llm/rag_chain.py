"""
Chuỗi RAG hỏi đáp (theo chatbot.py):

    câu hỏi -> (viết lại câu nối tiếp) -> Hybrid search ở knowledge-service -> prompt nghiêm ngặt có trích dẫn
            -> ChatOpenAI -> câu trả lời (stream) + nguồn trích dẫn
"""

import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from .. import clients
from ..config import settings
from ..prompts import ANSWER_SYSTEM_PROMPT, CONDENSE_SYSTEM_PROMPT, NO_DOCUMENTS_TEXT, NOT_FOUND_TEXT
from .client import MISSING_KEY_MESSAGE, get_llm, text_of

logger = logging.getLogger(__name__)

answer_prompt = ChatPromptTemplate.from_messages([
    ("system", ANSWER_SYSTEM_PROMPT),
    MessagesPlaceholder("history"),
    ("human", "{question}"),
])


def condense_question(question: str, history: list, model: str) -> str:
    """Viết lại câu hỏi nối tiếp thành câu hỏi độc lập (để tìm đúng tài liệu). Lỗi thì dùng câu gốc."""
    if not history:
        return question
    try:
        shortened = [type(m)(content=m.content[:1500]) for m in history]
        messages = [SystemMessage(content=CONDENSE_SYSTEM_PROMPT), *shortened,
                    HumanMessage(content=f"Câu hỏi mới nhất cần viết lại: {question}")]
        rewritten = text_of(get_llm(model, effort="minimal").invoke(messages)).strip()
        return rewritten or question
    except Exception:  # noqa: BLE001
        logger.exception("Không viết lại được câu hỏi nối tiếp, dùng câu gốc")
        return question


def _label(src: dict) -> str:
    where = f"{src['page']}" if src["page"] == src["page_end"] else f"{src['page']}–{src['page_end']}"
    return f'Tài liệu "{src["title"]}", {src["page_label"]} {where}'


def build_context(hits: list[dict]) -> tuple[str, list[dict]]:
    """Gom các đoạn tìm được theo (tài liệu, trang) và đánh số nguồn [1], [2]..."""
    grouped: dict[tuple, dict] = {}
    for hit in hits:
        key = (hit["doc_id"], hit["page"], hit["page_end"])
        entry = grouped.setdefault(key, {
            "doc_id": hit["doc_id"], "title": hit["title"], "page": hit["page"], "page_end": hit["page_end"],
            "page_label": hit["page_label"], "texts": [],
        })
        entry["texts"].append(hit["text"])

    context_parts, sources = [], []
    for n, entry in enumerate(grouped.values(), start=1):
        label = _label(entry)
        context_parts.append(f"[{n}] ({label})\n" + "\n...\n".join(entry["texts"]))
        sources.append({
            "n": n, "doc_id": entry["doc_id"], "title": entry["title"], "label": label,
            "page": entry["page"], "page_end": entry["page_end"],
            "snippet": " ".join(entry["texts"][0].split())[:240],
        })
    return "\n\n".join(context_parts), sources


def used_sources(answer: str, sources: list[dict]) -> list[dict]:
    """Chỉ giữ các nguồn [n] mà câu trả lời thực sự dùng."""
    if NOT_FOUND_TEXT in answer:
        return []
    used = set()
    for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", answer):
        used.update(int(n) for n in re.split(r"\s*,\s*", group))
    picked = [s for s in sources if s["n"] in used]
    return picked or sources[:3]


def stream_answer(subject: dict, user_id: int, question: str, history: list, model: str):
    """
    Generator trả về lần lượt:
      ("token", "chữ ...")   nhiều lần
      ("sources", [...])     một lần ở cuối (có thể rỗng)
    history: danh sách message LangChain của các lượt trước (bộ nhớ hội thoại).
    """
    if not settings.openai_api_key:
        raise RuntimeError(MISSING_KEY_MESSAGE)

    standalone = condense_question(question, history, model)
    result = clients.search_knowledge(subject["id"], user_id, standalone, settings.retrieval_top_k)

    if result["indexed_documents"] == 0:
        yield "token", NO_DOCUMENTS_TEXT
        yield "sources", []
        return
    if not result["hits"]:
        yield "token", NOT_FOUND_TEXT
        yield "sources", []
        return

    context, sources = build_context(result["hits"])
    chain = answer_prompt | get_llm(model)

    answer = ""
    for chunk in chain.stream({
        "subject": subject["name"], "not_found": NOT_FOUND_TEXT, "context": context,
        "history": history, "question": question,
    }):
        text = text_of(chunk)
        if text:
            answer += text
            yield "token", text

    yield "sources", used_sources(answer, sources)
