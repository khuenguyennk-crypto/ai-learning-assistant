import api, { tokenStore } from "./axios";

export const getConversations = (subjectId) =>
    api.get("/chat/conversations", { params: { subject_id: subjectId } }).then((r) => r.data);

export const getMessages = (conversationId) =>
    api.get(`/chat/conversations/${conversationId}/messages`).then((r) => r.data);

export const deleteConversation = (conversationId) => api.delete(`/chat/conversations/${conversationId}`);

// Hỏi đáp dạng streaming (Server-Sent Events qua fetch, vì EventSource không gửi được JWT/POST).
// onEvent(event, data) được gọi cho từng sự kiện: "meta" | "token" | "done" | "error"
export async function streamMessage({ content, conversationId, subjectId, model }, onEvent, signal) {
    const res = await fetch(`${import.meta.env.VITE_API_URL || ""}/api/chat/stream`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${tokenStore.access}`,
        },
        body: JSON.stringify({
            content,
            conversation_id: conversationId || null,
            subject_id: subjectId || null,
            model,
        }),
        signal,
    });

    if (res.status === 401) {
        tokenStore.clear();
        window.location.href = "/login";
        throw new Error("Phiên đăng nhập đã hết hạn.");
    }
    if (!res.ok) {
        let message = `Gửi tin nhắn thất bại (${res.status})`;
        try {
            const data = await res.json();
            if (typeof data.detail === "string") message = data.detail;
            else if (Array.isArray(data.detail) && data.detail[0]?.msg) message = data.detail[0].msg;
        } catch {
            /* giữ thông báo mặc định */
        }
        throw new Error(message);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        // Mỗi sự kiện kết thúc bằng một dòng trống
        let end;
        while ((end = buffer.indexOf("\n\n")) !== -1) {
            const block = buffer.slice(0, end);
            buffer = buffer.slice(end + 2);

            let event = "message";
            let data = "";
            for (const line of block.split("\n")) {
                if (line.startsWith("event:")) event = line.slice(6).trim();
                else if (line.startsWith("data:")) data += line.slice(5).trim();
            }
            if (data) onEvent(event, JSON.parse(data));
        }
    }
}
