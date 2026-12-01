-- Chạy tự động một lần khi PostgreSQL khởi tạo volume lần đầu.
-- Mỗi microservice dùng MỘT CSDL RIÊNG (database-per-service): không service nào đọc bảng của service khác.
CREATE DATABASE auth_db;
CREATE DATABASE learning_db;
CREATE DATABASE document_db;
CREATE DATABASE knowledge_db;
CREATE DATABASE assistant_db;
