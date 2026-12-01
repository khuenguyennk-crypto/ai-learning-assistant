# AI Learning Assistant — hệ thống hỗ trợ học tập với AI (RAG) theo kiến trúc microservice

Người dùng tạo môn học, upload tài liệu (PDF/DOCX/TXT), hệ thống đưa tài liệu vào kho tri thức (FAISS) và AI trả lời
câu hỏi **chỉ dựa trên tài liệu**, kèm **nguồn trích dẫn** (tài liệu + số trang). Phần RAG theo `chatbot.py`:
Hybrid search (BM25 + FAISS, gộp RRF; 20 ứng viên mỗi nhánh, giữ 8 đoạn) + prompt nghiêm ngặt + `ChatOpenAI`.

## Kiến trúc

```
Frontend (React, nginx :5173)
      │  /api
      ▼
API Gateway :8000  ── xác thực JWT, gắn X-User-Id, chuyển tiếp (hỗ trợ SSE)
  ├─► auth-service        :8001  auth_db       (Google OAuth + email/mật khẩu, cấp JWT)
  ├─► learning-service    :8002  learning_db   (môn học)
  ├─► document-service    :8003  document_db   (upload, lưu trữ, parse tài liệu)
  │        └─► knowledge-service (gửi trang để đánh chỉ mục, theo dõi tiến trình)
  ├─► knowledge-service   :8004  knowledge_db + FAISS (chunking, embeddings, hybrid search)
  └─► ai-assistant-service:8005  assistant_db  (RAG hỏi đáp, lịch sử chat)
           └─► learning-service (kiểm tra môn) + knowledge-service (tìm ngữ cảnh) + OpenAI
```

| Service | Chức năng cốt lõi |
|---|---|
| learning-service | Learning Management — quản lý môn học |
| document-service | Learning Material Management — tiếp nhận, lưu trữ, quản lý, xử lý tài liệu |
| knowledge-service | Knowledge Base Management — chunking, embeddings, vector store, tìm kiếm ngữ nghĩa |
| ai-assistant-service | AI-Powered Question Answering — hỏi đáp có trích dẫn nguồn, lịch sử chat |
| auth-service | Chức năng hỗ trợ — đăng nhập, JWT |

Dịch vụ bên thứ ba: **OpenAI API** (embeddings + LLM), **Google OAuth** (tùy chọn).
Cơ sở dữ liệu: PostgreSQL, **5 database riêng** (database-per-service) + FAISS cho vector.

## Chạy

1. Mở `.env`, điền `OPENAI_API_KEY` (bắt buộc), đổi `JWT_SECRET`. Google OAuth là tùy chọn (`GOOGLE_CLIENT_ID`, `VITE_GOOGLE_CLIENT_ID`).
2. `docker compose up -d --build`
3. Mở http://localhost:5173 → đăng ký tài khoản → thêm môn học → upload file trong `sample-data/` → **Đọc tài liệu** → vào môn học để hỏi đáp.

Swagger: Gateway http://localhost:8000/docs · từng service http://localhost:8001 … 8005 `/docs` (chỉ mở trên máy bạn).
Kiểm tra tình trạng: http://localhost:8000/api/health. PostgreSQL mở ở `127.0.0.1:5433` để xem bảng khi vẽ ERD.

## Luồng chính
- **Đọc tài liệu**: `POST /documents/{id}/process` → document-service parse thành các trang → knowledge-service chunk (1200/200) → embedding (`text-embedding-3-large`) → lưu FAISS; tiến trình % được đồng bộ về bảng `documents`.
- **Hỏi đáp**: ai-assistant viết lại câu hỏi nối tiếp (nếu có lịch sử) → `knowledge /search` → ghép ngữ cảnh đánh số [1], [2] → LLM stream → lưu tin nhắn + nguồn.
- **Xóa môn học**: learning-service xóa tài liệu (và vector) + lịch sử chat ở service tương ứng rồi mới xóa môn.

Chi tiết: `docs/API.md`, `docs/ERD.md`.

## Giới hạn đã biết
- Service nội bộ tin header `X-User-Id` từ Gateway; vì vậy chỉ publish cổng service ra `127.0.0.1`. Production nên thêm khóa nội bộ hoặc mTLS.
- Tác vụ đọc tài liệu chạy nền trong tiến trình service (không dùng hàng đợi); nếu service khởi động lại giữa chừng, tài liệu được đánh dấu lỗi để bấm đọc lại.
- Xóa môn học là gọi đồng bộ nhiều service, không phải giao dịch phân tán: nếu một bước lỗi thì môn học được giữ lại để thử xóa lại.
