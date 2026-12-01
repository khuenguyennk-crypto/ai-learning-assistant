from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AskRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000, description="Câu hỏi của người dùng")
    conversation_id: int | None = Field(default=None, description="Tiếp tục hội thoại cũ")
    subject_id: int | None = Field(default=None, description="Bắt buộc khi tạo hội thoại mới")
    model: str | None = Field(default=None, examples=["gpt-5-mini"])

    @model_validator(mode="after")
    def check_target(self):
        self.content = self.content.strip()
        if not self.content:
            raise ValueError("Câu hỏi không được để trống")
        if self.conversation_id is None and self.subject_id is None:
            raise ValueError("Cần conversation_id hoặc subject_id")
        return self


class SourceOut(BaseModel):
    n: int
    doc_id: int
    title: str
    label: str
    page: int
    page_end: int
    snippet: str


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    sources: list[SourceOut] | None = None
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    title: str
    created_at: datetime
    updated_at: datetime


class AskResponse(BaseModel):
    conversation: ConversationOut
    user_message: MessageOut
    bot_message: MessageOut
