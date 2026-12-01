# ERD (mỗi service một database riêng, quan hệ giữa service là quan hệ logic - không có khóa ngoại chéo DB)

## auth_db — Auth Service
**users**: `id` PK, `email` UK, `full_name`, `avatar`, `password_hash` (NULL nếu chỉ dùng Google), `google_id` UK, `is_active`, `created_at`

## learning_db — Learning Service
**subjects**: `id` PK, `owner_id` (→ users.id), `code`, `name`, `description`, `created_at`, `updated_at` — UK (`owner_id`, `code`)

## document_db — Document Service
**documents**: `id` PK, `subject_id` (→ subjects.id), `owner_id` (→ users.id), `title`, `original_name`, `file_type`, `file_size`, `stored_path`, `status` (PENDING/PROCESSING/COMPLETED/FAILED), `progress`, `error_message`, `uploaded_at`, `processed_at`

## knowledge_db — Knowledge Service
**knowledge_documents**: `doc_id` PK (= documents.id), `subject_id`, `owner_id`, `title`, `source`, `status`, `progress`, `chunk_count`, `error_message`, `created_at`, `updated_at`

**chunks** (nằm trong FAISS, không phải bảng SQL — vẽ như thực thể phụ): `doc_id`, `subject_id`, `owner_id`, `title`, `source`, `page`, `page_end`, `page_label`, `start_index`, `text`, `vector`

## assistant_db — AI Assistant Service
**conversations**: `id` PK, `user_id` (→ users.id), `subject_id` (→ subjects.id), `title`, `created_at`, `updated_at`

**messages**: `id` PK, `conversation_id` FK → conversations.id (ON DELETE CASCADE), `role` (user/assistant), `content`, `sources` (JSON), `created_at`

## Quan hệ
| Quan hệ | Loại | Ghi chú |
|---|---|---|
| users — subjects | 1 : N | một người dùng có nhiều môn |
| subjects — documents | 1 : N | một môn có nhiều tài liệu |
| users — documents | 1 : N | người upload |
| documents — knowledge_documents | 1 : 1 | cùng khóa `doc_id` |
| knowledge_documents — chunks | 1 : N | các đoạn văn + vector |
| users — conversations | 1 : N | |
| subjects — conversations | 1 : N | mỗi hội thoại thuộc một môn |
| conversations — messages | 1 : N | khóa ngoại thật (cùng DB) |
