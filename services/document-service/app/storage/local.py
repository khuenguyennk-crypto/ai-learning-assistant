"""Lưu file tài liệu trên đĩa: <STORAGE_DIR>/subject_<id>/<uuid>.<đuôi>  (tên gốc lưu trong CSDL)."""

import uuid
from pathlib import Path

from fastapi import UploadFile

from ..config import settings

CHUNK = 1024 * 1024


class FileTooLarge(Exception):
    pass


def absolute_path(stored_path: str) -> Path:
    return settings.storage_dir / stored_path


def save_upload(file: UploadFile, subject_id: int, extension: str) -> tuple[str, int]:
    """Ghi file theo từng khối 1MB, dừng ngay nếu vượt dung lượng cho phép. Trả về (đường dẫn tương đối, số byte)."""
    relative = f"subject_{subject_id}/{uuid.uuid4().hex}.{extension}"
    target = absolute_path(relative)
    target.parent.mkdir(parents=True, exist_ok=True)

    size = 0
    try:
        with open(target, "wb") as out:
            while block := file.file.read(CHUNK):
                size += len(block)
                if size > settings.max_upload_bytes:
                    raise FileTooLarge()
                out.write(block)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    return relative, size


def delete_file(stored_path: str) -> None:
    absolute_path(stored_path).unlink(missing_ok=True)
