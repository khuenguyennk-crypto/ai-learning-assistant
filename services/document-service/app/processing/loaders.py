"""
Đọc file tài liệu (PDF / DOCX / TXT) thành danh sách "trang" để chunking + trích dẫn nguồn.

Mỗi phần tử: {"page": số thứ tự, "label": "trang" | "phần", "text": nội dung}
  - PDF : đúng số trang của file.
  - DOCX: số trang theo dấu ngắt trang Word đã lưu trong file; nếu không có thì chia thành các "phần" (~3000 ký tự).
  - TXT : chia thành các "phần" (~3000 ký tự).
"""

import codecs

TXT_SECTION_CHARS = 3000
FORMAT_ERROR = "Sai định dạng: chỉ chấp nhận TXT, PDF, DOCX."


def load_pages(path, file_type):
    loaders = {"pdf": _load_pdf, "docx": _load_docx, "txt": _load_txt}
    loader = loaders.get((file_type or "").lower())
    if loader is None:
        raise ValueError(FORMAT_ERROR)

    pages = [p for p in loader(str(path)) if p["text"].strip()]
    if not pages:
        raise ValueError("Không đọc được nội dung chữ trong tài liệu (file rỗng hoặc là ảnh scan).")
    return pages


def _split_sections(text):
    """Chia văn bản dài thành các "phần" ~TXT_SECTION_CHARS ký tự, ngắt theo dòng."""
    sections, current, size = [], [], 0
    for line in text.splitlines(keepends=True):
        pieces = [line[i:i + TXT_SECTION_CHARS] for i in range(0, len(line), TXT_SECTION_CHARS)] or [line]
        for piece in pieces:
            current.append(piece)
            size += len(piece)
            if size >= TXT_SECTION_CHARS:
                sections.append("".join(current))
                current, size = [], 0
    if current:
        sections.append("".join(current))
    return [{"page": i, "label": "phần", "text": s} for i, s in enumerate(sections, start=1)]


def _load_pdf(path):
    from pypdf import PdfReader

    reader = PdfReader(path)
    if reader.is_encrypted and not reader.decrypt(""):
        raise ValueError("PDF đang đặt mật khẩu nên không thể đọc.")
    return [
        {"page": number, "label": "trang", "text": page.extract_text() or ""}
        for number, page in enumerate(reader.pages, start=1)
    ]


def _load_docx(path):
    from docx import Document as DocxDocument
    from docx.oxml.ns import qn

    body = DocxDocument(path).element.body
    w_t, w_p, w_tab, w_br = qn("w:t"), qn("w:p"), qn("w:tab"), qn("w:br")
    w_type, w_rendered = qn("w:type"), qn("w:lastRenderedPageBreak")

    use_rendered = next(body.iter(w_rendered), None) is not None

    pages = [[]]
    for el in body.iter():
        tag = el.tag
        if tag == w_t:
            pages[-1].append(el.text or "")
        elif tag == w_tab:
            pages[-1].append("\t")
        elif tag == w_p:
            pages[-1].append("\n")
        elif (use_rendered and tag == w_rendered) or (
            not use_rendered and tag == w_br and el.get(w_type) == "page"
        ):
            pages.append([])

    if len(pages) == 1:
        return _split_sections("".join(pages[0]))
    return [
        {"page": number, "label": "trang", "text": "".join(parts)}
        for number, parts in enumerate(pages, start=1)
    ]


def _load_txt(path):
    with open(path, "rb") as f:
        raw = f.read()

    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        text = raw.decode("utf-16")
    else:
        text = raw.decode("latin-1")
        for encoding in ("utf-8-sig", "cp1258"):  # cp1258 = tiếng Việt Windows
            try:
                text = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
    return _split_sections(text)
