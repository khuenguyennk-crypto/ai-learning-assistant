from bisect import bisect_right

from langchain_text_splitters import RecursiveCharacterTextSplitter

PAGE_JOINER = "\n\n"


def split_document(pages, base_metadata, chunk_size, chunk_overlap):
    full_text, starts = "", []  # starts[i] = vị trí bắt đầu của trang thứ i trong full_text
    for page in pages:
        if full_text:
            full_text += PAGE_JOINER
        starts.append(len(full_text))
        full_text += page["text"]

    def page_at(offset):
        return pages[max(0, bisect_right(starts, offset) - 1)]

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
        strip_whitespace=True,
    )
    texts, metadatas, last_start = [], [], 0
    for chunk in splitter.create_documents([full_text]):
        if not chunk.page_content.strip():
            continue
        start = chunk.metadata.get("start_index", -1)
        start = last_start if start < 0 else start
        last_start = start
        first, last = page_at(start), page_at(start + len(chunk.page_content) - 1)
        texts.append(chunk.page_content)
        metadatas.append({
            **base_metadata,
            "page": first["page"],
            "page_end": last["page"],
            "page_label": first["label"],
            "start_index": start,
        })
    return texts, metadatas
