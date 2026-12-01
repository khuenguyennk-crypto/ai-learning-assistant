import { useEffect, useRef } from "react";

import ChatInput from "./ChatInput";
import ChatMessage from "./ChatMessage";
import ModelSelector from "./ModelSelector";

const SUGGESTIONS = ["Tóm tắt nội dung chính của tài liệu", "Giải thích khái niệm quan trọng nhất", "Tạo 5 câu hỏi ôn tập"];

function ChatBox({ subject, messages, sending, error, model, onModelChange, onSend }) {
    const bottomRef = useRef(null);

    // Tự cuộn xuống tin nhắn mới nhất (đang stream thì cuộn tức thì để khỏi giật)
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: sending ? "auto" : "smooth" });
    }, [messages, sending]);

    // Chỉ hiện "đang trả lời..." khi chữ đầu tiên của bot chưa về
    const waitingFirstToken = sending && messages[messages.length - 1]?.role !== "assistant";

    return (
        <main className="chat-area">
            <header className="chat-header">
                <div>
                    <h2>{subject?.name || "Đang tải..."}</h2>
                    <p>AI sẽ trả lời dựa trên tài liệu của môn học và ghi rõ nguồn trích dẫn</p>
                </div>
                <ModelSelector value={model} onChange={onModelChange} disabled={sending} />
            </header>

            <div className="chat-content">
                {messages.length === 0 && !sending && (
                    <div className="chat-empty text-center text-secondary py-5">
                        <h4>Bạn muốn hỏi gì về môn {subject?.code}?</h4>
                        <p className="mb-0">Nhập câu hỏi bên dưới hoặc chọn một gợi ý.</p>
                    </div>
                )}

                {messages.map((message) => (
                    <ChatMessage key={message.key ?? message.id} message={message} />
                ))}

                {waitingFirstToken && (
                    <div className="message ai-message typing">
                        <span className="spinner-grow spinner-grow-sm me-2" /> AI đang trả lời...
                    </div>
                )}

                {error && <div className="alert alert-danger py-2 small">{error}</div>}
                <div ref={bottomRef} />
            </div>

            {messages.length === 0 && (
                <div className="quick-actions">
                    {SUGGESTIONS.map((s) => (
                        <button key={s} type="button" onClick={() => onSend(s)} disabled={sending}>{s}</button>
                    ))}
                </div>
            )}

            <ChatInput onSend={onSend} disabled={sending} />
        </main>
    );
}

export default ChatBox;
