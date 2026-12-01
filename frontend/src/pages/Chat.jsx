import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { errorMessage } from "../api/axios";
import { deleteConversation, getConversations, getMessages, streamMessage } from "../api/chat";
import { getDocuments } from "../api/document";
import { getSubject } from "../api/subject";
import ChatBox from "../components/chat/ChatBox";
import { DEFAULT_MODEL } from "../components/chat/ModelSelector";
import Sidebar from "../components/common/Sidebar";

import "../components/common/Sidebar.css";
import "./Chat.css";

function Chat() {
    const { subjectId } = useParams();
    const navigate = useNavigate();

    const [subject, setSubject] = useState(null);
    const [documents, setDocuments] = useState([]);
    const [conversations, setConversations] = useState([]);
    const [activeId, setActiveId] = useState(null);
    const [messages, setMessages] = useState([]);
    const [sending, setSending] = useState(false);
    const [error, setError] = useState("");
    const [model, setModel] = useState(DEFAULT_MODEL);
    const abortRef = useRef(null);

    // Rời trang khi bot đang trả lời -> ngắt kết nối stream
    useEffect(() => () => abortRef.current?.abort(), []);

    // Tải thông tin môn, tài liệu và lịch sử chat
    useEffect(() => {
        Promise.all([getSubject(subjectId), getDocuments({ subject_id: subjectId }), getConversations(subjectId)])
            .then(([s, docs, convs]) => {
                setSubject(s);
                setDocuments(docs);
                setConversations(convs);
            })
            .catch((err) => setError(errorMessage(err, "Không mở được môn học")));
    }, [subjectId]);

    // Mở 1 hội thoại cũ -> tải lại toàn bộ tin nhắn từ CSDL
    const openConversation = useCallback(async (id) => {
        if (sending) return; // đang nhận câu trả lời thì chưa cho chuyển hội thoại
        setActiveId(id);
        setError("");
        try {
            setMessages(await getMessages(id));
        } catch (err) {
            setError(errorMessage(err));
        }
    }, [sending]);

    const newConversation = () => {
        if (sending) return;
        setActiveId(null);
        setMessages([]);
    };

    const removeConversation = async (id) => {
        if (!window.confirm("Xóa cuộc trò chuyện này?")) return;
        try {
            await deleteConversation(id);
            setConversations((list) => list.filter((c) => c.id !== id));
            if (id === activeId) newConversation();
        } catch (err) {
            setError(errorMessage(err, "Không xóa được cuộc trò chuyện"));
        }
    };

    const handleSend = async (text) => {
        setError("");
        setSending(true);

        // Hiện tin nhắn của user ngay lập tức; câu trả lời của bot sẽ hiện dần khi stream về
        const userKey = `temp-${Date.now()}`;
        const botKey = `${userKey}-bot`;
        setMessages((list) => [...list, { id: userKey, key: userKey, role: "user", content: text }]);

        const updateConversation = (conversation) => {
            setActiveId(conversation.id);
            setConversations((list) => [conversation, ...list.filter((c) => c.id !== conversation.id)]);
        };

        // Giữ nguyên `key` khi thay tin nhắn tạm bằng tin nhắn thật để React không dựng lại component
        const replaceMessage = (key, real) =>
            setMessages((list) => list.map((m) => (m.key === key ? { ...real, key } : m)));

        let saved = false; // server đã lưu tin nhắn của user chưa
        abortRef.current = new AbortController();

        try {
            await streamMessage(
                { content: text, conversationId: activeId, subjectId, model },
                (event, data) => {
                    if (event === "meta") {
                        saved = true;
                        replaceMessage(userKey, data.user_message);
                        updateConversation(data.conversation);
                    } else if (event === "token") {
                        setMessages((list) =>
                            list.some((m) => m.key === botKey)
                                ? list.map((m) => (m.key === botKey ? { ...m, content: m.content + data.text } : m))
                                : [...list, { id: botKey, key: botKey, role: "assistant", content: data.text }]
                        );
                    } else if (event === "done") {
                        replaceMessage(botKey, data.bot_message); // kèm nguồn trích dẫn
                        updateConversation(data.conversation);
                    } else if (event === "error") {
                        throw new Error(data.detail);
                    }
                },
                abortRef.current.signal
            );
        } catch (err) {
            if (err.name === "AbortError") return;
            // Chưa gửi được thì bỏ tin nhắn tạm; đã lưu rồi thì giữ lại, chỉ bỏ phần trả lời dở dang
            setMessages((list) => list.filter((m) => m.key !== botKey && (saved || m.key !== userKey)));
            setError(err.message || "Gửi tin nhắn thất bại");
        } finally {
            setSending(false);
        }
    };

    return (
        <div className="chat-page">
            <Sidebar
                subject={subject}
                documents={documents}
                conversations={conversations}
                activeId={activeId}
                onBack={() => navigate("/")}
                onNewChat={newConversation}
                onSelectConversation={openConversation}
                onDeleteConversation={removeConversation}
            />

            <ChatBox
                subject={subject}
                messages={messages}
                sending={sending}
                error={error}
                model={model}
                onModelChange={setModel}
                onSend={handleSend}
            />
        </div>
    );
}

export default Chat;
