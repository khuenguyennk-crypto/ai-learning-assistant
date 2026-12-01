import { ArrowLeft, FileText, MessageSquare, Plus, Trash2 } from "lucide-react";

import "./Sidebar.css";

function Sidebar({
    subject,
    documents = [],
    conversations = [],
    activeId,
    onBack,
    onNewChat,
    onSelectConversation,
    onDeleteConversation,
}) {
    return (
        <aside className="sidebar">

            <div className="sidebar-top">
                <button type="button" className="sidebar-back-btn" onClick={onBack}>
                    <ArrowLeft size={16} /> Quay lại
                </button>
                <h2 className="sidebar-title">{subject ? subject.code : "AI Learning Assistant"}</h2>
                {subject && <p className="small mb-0">{subject.name}</p>}
            </div>

            <button type="button" className="btn btn-primary btn-sm w-100 my-3" onClick={onNewChat}>
                <Plus size={16} /> Cuộc trò chuyện mới
            </button>

            {/* TÀI LIỆU CỦA MÔN */}
            <div className="sidebar-section">
                <div className="sidebar-section-header">
                    <h3>Tài liệu ({documents.length})</h3>
                </div>
                <div className="sidebar-documents">
                    {documents.length === 0 && <p className="small">Môn này chưa có tài liệu.</p>}
                    {documents.map((doc) => (
                        <div key={doc.id} className="sidebar-document" title={doc.original_name}>
                            <FileText size={15} className="flex-shrink-0" />
                            <span>{doc.title}</span>
                        </div>
                    ))}
                </div>
            </div>

            {/* LỊCH SỬ CHAT (lưu trong CSDL) */}
            <div className="sidebar-section sidebar-history-section">
                <div className="sidebar-section-header">
                    <h3>Lịch sử chat</h3>
                </div>
                <div className="sidebar-history">
                    {conversations.length === 0 && <p className="small">Chưa có cuộc trò chuyện nào.</p>}
                    {conversations.map((chat) => (
                        <div
                            key={chat.id}
                            className={`sidebar-history-item ${chat.id === activeId ? "active" : ""}`}
                            onClick={() => onSelectConversation(chat.id)}
                            role="button"
                            tabIndex={0}
                            onKeyDown={(e) => e.key === "Enter" && onSelectConversation(chat.id)}
                        >
                            <MessageSquare size={14} className="flex-shrink-0" />
                            <span title={chat.title}>{chat.title}</span>
                            <button
                                type="button"
                                className="sidebar-history-delete"
                                title="Xóa"
                                onClick={(e) => {
                                    e.stopPropagation();
                                    onDeleteConversation(chat.id);
                                }}
                            >
                                <Trash2 size={14} />
                            </button>
                        </div>
                    ))}
                </div>
            </div>
        </aside>
    );
}

export default Sidebar;
