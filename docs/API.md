# Danh sách API

Tất cả API công khai đi qua **API Gateway** (`http://localhost:8000`, Swagger: `/docs`). Trừ 3 API đăng nhập/đăng ký,
mọi API cần header `Authorization: Bearer <access_token>`. Gateway kiểm tra JWT rồi gắn `X-User-Id` cho service phía sau.

## 1. Auth Service (`/api/auth`)
| Method | Đường dẫn | Mô tả |
|---|---|---|
| POST | /api/auth/register | Đăng ký bằng email + mật khẩu, trả JWT |
| POST | /api/auth/login | Đăng nhập bằng email + mật khẩu, trả JWT |
| POST | /api/auth/google | Đăng nhập Google OAuth (gửi `id_token`), trả JWT |
| GET | /api/auth/me | Thông tin người dùng hiện tại |

## 2. Learning Service (`/api/subjects`)
| Method | Đường dẫn | Mô tả |
|---|---|---|
| GET | /api/subjects?search= | Danh sách môn học của tôi |
| POST | /api/subjects | Thêm môn học `{code, name, description}` |
| GET | /api/subjects/{id} | Chi tiết môn học |
| PUT | /api/subjects/{id} | Sửa môn học |
| DELETE | /api/subjects/{id} | Xóa môn học (kèm tài liệu, vector, lịch sử chat) |

## 3. Document Service (`/api/documents`)
| Method | Đường dẫn | Mô tả |
|---|---|---|
| POST | /api/documents | Upload (multipart: `subject_id`, `title`, `file`; PDF/DOCX/TXT, tối đa 20MB) |
| GET | /api/documents?subject_id= | Danh sách tài liệu (kèm `status`, `progress`) |
| GET | /api/documents/{id} | Chi tiết / trạng thái |
| GET | /api/documents/{id}/download | Tải file gốc |
| POST | /api/documents/{id}/process | Đọc tài liệu: parse → chunk → embedding → FAISS (chạy nền, 202) |
| DELETE | /api/documents/{id} | Xóa tài liệu + vector |

## 4. Knowledge Service (`/api/knowledge`)
| Method | Đường dẫn | Mô tả |
|---|---|---|
| POST | /api/knowledge/search | Tìm đoạn liên quan `{subject_id, query, top_k}` (Hybrid BM25 + ngữ nghĩa, RRF) |
| GET | /api/knowledge/documents?subject_id= | Tài liệu đã nằm trong kho tri thức (trạng thái, số chunk) |

## 5. AI Assistant Service (`/api/chat`)
| Method | Đường dẫn | Mô tả |
|---|---|---|
| POST | /api/chat/stream | Hỏi đáp streaming (SSE: `meta` → `token`… → `done` kèm nguồn / `error`) |
| POST | /api/chat/ask | Hỏi đáp không streaming (tiện test trên Swagger) |
| GET | /api/chat/conversations?subject_id= | Lịch sử chat |
| GET | /api/chat/conversations/{id}/messages | Tin nhắn của một hội thoại (kèm `sources`) |
| DELETE | /api/chat/conversations/{id} | Xóa hội thoại |

Body hỏi đáp: `{"content": "...", "subject_id": 1}` (hội thoại mới) hoặc `{"content": "...", "conversation_id": 5}` (tiếp tục); `model` tùy chọn.

## 6. API nội bộ (service gọi service, KHÔNG qua Gateway)
| Service | Method | Đường dẫn | Dùng bởi |
|---|---|---|---|
| learning | GET | /internal/subjects/{id}?owner_id= | document, ai-assistant (kiểm tra quyền sở hữu môn) |
| learning → document | DELETE | /internal/subjects/{id}/documents?owner_id= | khi xóa môn |
| learning → assistant | DELETE | /internal/subjects/{id}/conversations?owner_id= | khi xóa môn |
| knowledge | POST | /knowledge/documents | document-service gửi các trang để đánh chỉ mục |
| knowledge | GET | /knowledge/documents/{doc_id} | document-service theo dõi tiến trình |
| knowledge | DELETE | /knowledge/documents/{doc_id} | document-service khi xóa/đọc lại |
| knowledge | POST | /knowledge/search | ai-assistant lấy ngữ cảnh |
| mọi service | GET | /health | healthcheck |
