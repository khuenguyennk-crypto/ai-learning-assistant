import { useState } from "react";
import { SendHorizontal } from "lucide-react";

const MAX_CHARS = 4000;

function ChatInput({ onSend, disabled = false }) {
    const [message, setMessage] = useState("");

    const handleSend = () => {
        const text = message.trim();
        if (!text || disabled) return;
        onSend(text);
        setMessage("");
    };

    const handleKeyDown = (e) => {
        if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            handleSend();
        }
    };

    return (
        <div className="chat-input-area">
            <div className="chat-input">
                <textarea
                    placeholder="Hỏi về tài liệu của môn học này"
                    rows={1}
                    value={message}
                    maxLength={MAX_CHARS}
                    onChange={(e) => setMessage(e.target.value)}
                    onKeyDown={handleKeyDown}
                />
                {message.length >= MAX_CHARS * 0.8 && (
                    <span
                        style={{
                            flexShrink: 0,
                            marginLeft: 8,
                            fontSize: 12,
                            color: message.length >= MAX_CHARS ? "#dc3545" : "#8a94a6",
                        }}
                    >
                        {message.length}/{MAX_CHARS}
                    </span>
                )}
            </div>
            <button type="button" className="send-btn" onClick={handleSend}
                    disabled={!message.trim() || disabled} aria-label="Gửi">
                <SendHorizontal size={18} />
            </button>
        </div>
    );
}

export default ChatInput;
