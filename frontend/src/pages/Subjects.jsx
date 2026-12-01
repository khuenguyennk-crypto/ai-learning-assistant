import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileText, Pencil, Plus, Trash2 } from "lucide-react";

import { errorMessage } from "../api/axios";
import { createSubject, deleteSubject, getSubjects, updateSubject } from "../api/subject";
import "./Dashboard.css";

function formatDate(value) {
    return value ? new Date(value).toLocaleDateString("vi-VN") : "";
}

// Hộp thoại thêm / sửa môn học
function SubjectModal({ subject, onClose, onSaved }) {
    const [form, setForm] = useState({
        code: subject?.code || "",
        name: subject?.name || "",
        description: subject?.description || "",
    });
    const [error, setError] = useState("");
    const [saving, setSaving] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError("");
        setSaving(true);
        try {
            const saved = subject ? await updateSubject(subject.id, form) : await createSubject(form);
            onSaved(saved);
        } catch (err) {
            setError(errorMessage(err, "Không lưu được môn học"));
            setSaving(false);
        }
    };

    return (
        <>
            <div className="modal d-block" tabIndex={-1} role="dialog" aria-modal="true">
                <div className="modal-dialog modal-dialog-centered">
                    <form className="modal-content" onSubmit={handleSubmit}>
                        <div className="modal-header">
                            <h5 className="modal-title">{subject ? "Sửa môn học" : "Thêm môn học"}</h5>
                            <button type="button" className="btn-close" aria-label="Đóng" onClick={onClose} />
                        </div>
                        <div className="modal-body">
                            {error && <div className="alert alert-danger py-2 small">{error}</div>}
                            <div className="mb-3">
                                <label className="form-label small fw-semibold">Mã môn</label>
                                <input className="form-control" required maxLength={20} placeholder="VD: LSD101"
                                       value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} />
                            </div>
                            <div className="mb-3">
                                <label className="form-label small fw-semibold">Tên môn</label>
                                <input className="form-control" required maxLength={255} placeholder="VD: Lịch sử Đảng"
                                       value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
                            </div>
                            <div>
                                <label className="form-label small fw-semibold">Mô tả (không bắt buộc)</label>
                                <textarea className="form-control" rows={3} maxLength={2000} value={form.description}
                                          onChange={(e) => setForm({ ...form, description: e.target.value })} />
                            </div>
                        </div>
                        <div className="modal-footer">
                            <button type="button" className="btn btn-outline-secondary" onClick={onClose}>Hủy</button>
                            <button className="btn btn-primary" disabled={saving}>{saving ? "Đang lưu..." : "Lưu"}</button>
                        </div>
                    </form>
                </div>
            </div>
            <div className="modal-backdrop show" />
        </>
    );
}

function Subjects() {
    const navigate = useNavigate();

    const [subjects, setSubjects] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [search, setSearch] = useState("");
    const [viewMode, setViewMode] = useState("grid");
    const [editing, setEditing] = useState(null); // null = đóng, {} = thêm mới, {…} = sửa

    useEffect(() => {
        getSubjects()
            .then(setSubjects)
            .catch((err) => setError(errorMessage(err, "Không tải được danh sách môn học")))
            .finally(() => setLoading(false));
    }, []);

    const filtered = useMemo(() => {
        const keyword = search.toLowerCase().trim();
        return subjects.filter((s) => [s.name, s.code].some((v) => v.toLowerCase().includes(keyword)));
    }, [subjects, search]);

    const openSubject = (subject) => navigate(`/subjects/${subject.id}/chat`);

    const handleSaved = (saved) => {
        setSubjects((list) => {
            const exists = list.some((s) => s.id === saved.id);
            const next = exists ? list.map((s) => (s.id === saved.id ? saved : s)) : [...list, saved];
            return next.sort((a, b) => a.code.localeCompare(b.code));
        });
        setEditing(null);
    };

    const handleDelete = async (subject) => {
        if (!window.confirm(`Xóa môn "${subject.name}"? Toàn bộ tài liệu và lịch sử chat của môn này cũng sẽ bị xóa.`)) return;
        try {
            await deleteSubject(subject.id);
            setSubjects((list) => list.filter((s) => s.id !== subject.id));
        } catch (err) {
            setError(errorMessage(err, "Không xóa được môn học"));
        }
    };

    // Nút trên thẻ môn học: không để click lan ra làm mở trang chat
    const actions = (subject) => (
        <div className="subject-actions" onClick={(e) => e.stopPropagation()}>
            <button type="button" className="btn btn-sm btn-outline-secondary" title="Quản lý tài liệu"
                    onClick={() => navigate(`/documents?subject=${subject.id}`)}><FileText size={15} /></button>
            <button type="button" className="btn btn-sm btn-outline-secondary" title="Sửa"
                    onClick={() => setEditing(subject)}><Pencil size={15} /></button>
            <button type="button" className="btn btn-sm btn-outline-danger" title="Xóa"
                    onClick={() => handleDelete(subject)}><Trash2 size={15} /></button>
        </div>
    );

    return (
        <div className="dashboard-page">
            <section className="dashboard-course-section">

                <div className="dashboard-course-header">
                    <div>
                        <h2>Môn học của tôi</h2>
                        <p>Chọn một môn để hỏi đáp với AI về tài liệu của môn đó</p>
                    </div>

                    <div className="dashboard-course-actions">
                        <input
                            type="text"
                            className="form-control form-control-sm dashboard-search-input"
                            placeholder="Tìm kiếm môn học"
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                        />
                        <span className="dashboard-course-count">{filtered.length} môn học</span>

                        <div className="btn-group dashboard-view-switch" role="group" aria-label="Chế độ hiển thị">
                            {["grid", "list"].map((mode) => (
                                <button
                                    key={mode}
                                    type="button"
                                    className={`btn dashboard-view-btn ${viewMode === mode ? "active" : ""}`}
                                    onClick={() => setViewMode(mode)}
                                    aria-pressed={viewMode === mode}
                                >
                                    {mode === "grid" ? "Grid" : "List"}
                                </button>
                            ))}
                        </div>

                        <button type="button" className="btn btn-primary btn-sm text-nowrap" onClick={() => setEditing({})}>
                            <Plus size={16} className="me-1" />Thêm môn học
                        </button>
                    </div>
                </div>

                {loading && <div className="text-center py-5"><div className="spinner-border text-primary" /></div>}
                {error && <div className="alert alert-danger">{error}</div>}

                {!loading && viewMode === "grid" && (
                    <div className="row g-4">
                        {filtered.map((subject) => (
                            <div className="col-12 col-md-6 col-xl-4" key={subject.id}>
                                <div className="dashboard-course-card subject-card" role="button" tabIndex={0}
                                     onClick={() => openSubject(subject)}
                                     onKeyDown={(e) => e.key === "Enter" && openSubject(subject)}>
                                    <div className="dashboard-card-top">
                                        <span className="dashboard-course-code">{subject.code}</span>
                                    </div>
                                    <div className="dashboard-card-content">
                                        <h3>{subject.name}</h3>
                                        <p>{subject.description || "Chưa có mô tả"}</p>
                                    </div>
                                    <div className="dashboard-card-footer">{actions(subject)}</div>
                                </div>
                            </div>
                        ))}
                    </div>
                )}

                {!loading && viewMode === "list" && filtered.length > 0 && (
                    <div className="table-responsive dashboard-list-wrapper">
                        <table className="table dashboard-course-table">
                            <thead>
                                <tr><th>Môn học</th><th>Mã môn</th><th>Mô tả</th><th>Ngày tạo</th><th /></tr>
                            </thead>
                            <tbody>
                                {filtered.map((subject) => (
                                    <tr key={subject.id} className="dashboard-table-row" onClick={() => openSubject(subject)}>
                                        <td className="dashboard-table-course-name"><strong>{subject.name}</strong></td>
                                        <td>{subject.code}</td>
                                        <td>{subject.description}</td>
                                        <td>{formatDate(subject.created_at)}</td>
                                        <td className="text-end">{actions(subject)}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}

                {!loading && !error && filtered.length === 0 && (
                    <div className="dashboard-empty">
                        <h3>{subjects.length === 0 ? "Chưa có môn học nào" : "Không tìm thấy môn học"}</h3>
                        <p>
                            {subjects.length === 0
                                ? "Bấm \"Thêm môn học\" để tạo môn đầu tiên, sau đó upload tài liệu cho môn đó."
                                : "Hãy thử tìm bằng tên môn hoặc mã môn."}
                        </p>
                    </div>
                )}
            </section>

            {editing && (
                <SubjectModal
                    subject={editing.id ? editing : null}
                    onClose={() => setEditing(null)}
                    onSaved={handleSaved}
                />
            )}
        </div>
    );
}

export default Subjects;
