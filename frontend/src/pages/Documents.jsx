import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { BookOpen, Download, Trash2, Upload } from "lucide-react";

import { errorMessage } from "../api/axios";
import { getSubjects } from "../api/subject";
import {
    deleteDocument,
    downloadDocument,
    getDocuments,
    processDocument,
    uploadDocument,
} from "../api/document";

const STATUS = {
    PENDING: { label: "Chờ xử lý", badge: "secondary" },
    PROCESSING: { label: "Đang xử lý", badge: "warning" },
    COMPLETED: { label: "Đã xử lý", badge: "success" },
    FAILED: { label: "Lỗi", badge: "danger" },
};

function formatSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function Documents() {
    const [searchParams] = useSearchParams();
    const [subjects, setSubjects] = useState([]);
    const [documents, setDocuments] = useState([]);
    const [filterSubject, setFilterSubject] = useState(searchParams.get("subject") || "");
    const [form, setForm] = useState({ subject_id: searchParams.get("subject") || "", title: "", file: null });
    const [progress, setProgress] = useState(null);
    const [message, setMessage] = useState(null);
    const fileInput = useRef(null);

    useEffect(() => {
        getSubjects()
            .then((list) => {
                setSubjects(list);
                if (list.length) setForm((f) => ({ ...f, subject_id: f.subject_id || String(list[0].id) }));
            })
            .catch((err) => setMessage({ type: "danger", text: errorMessage(err) }));
    }, []);

    const subjectCode = (id) => subjects.find((s) => s.id === id)?.code || id;

    const loadDocuments = () =>
        getDocuments(filterSubject ? { subject_id: filterSubject } : {})
            .then(setDocuments)
            .catch((err) => setMessage({ type: "danger", text: errorMessage(err) }));

    useEffect(() => {
        loadDocuments();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [filterSubject]);

    // Có tài liệu đang được đọc -> hỏi lại server mỗi 1,5 giây để cập nhật thanh tiến trình
    const hasProcessing = documents.some((d) => d.status === "PROCESSING");
    useEffect(() => {
        if (!hasProcessing) return undefined;
        const timer = setInterval(loadDocuments, 1500);
        return () => clearInterval(timer);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [hasProcessing, filterSubject]);

    const handleUpload = async (e) => {
        e.preventDefault();
        if (!form.file) return;
        setMessage(null);
        setProgress(0);
        try {
            await uploadDocument(form, setProgress);
            setMessage({
                type: "success",
                text: `Đã upload "${form.file.name}". Bấm "Đọc tài liệu" để AI dùng được tài liệu này.`,
            });
            setForm((f) => ({ ...f, title: "", file: null }));
            if (fileInput.current) fileInput.current.value = "";
            loadDocuments();
        } catch (err) {
            setMessage({ type: "danger", text: errorMessage(err, "Upload thất bại") });
        } finally {
            setProgress(null);
        }
    };

    // Đọc tài liệu -> kho tri thức. Bấm lại = xóa vector cũ và tạo mới
    const handleProcess = async (doc) => {
        if (doc.status === "COMPLETED" &&
            !window.confirm(`Đọc lại "${doc.title}"? Vector cũ sẽ bị xóa và tạo mới.`)) return;
        setMessage(null);
        try {
            const updated = await processDocument(doc.id);
            setDocuments((list) => list.map((d) => (d.id === updated.id ? updated : d)));
        } catch (err) {
            setMessage({ type: "danger", text: errorMessage(err, "Không đọc được tài liệu") });
            loadDocuments();
        }
    };

    const handleDelete = async (doc) => {
        if (!window.confirm(`Xóa tài liệu "${doc.title}"?`)) return;
        try {
            await deleteDocument(doc.id);
            setDocuments((list) => list.filter((d) => d.id !== doc.id));
        } catch (err) {
            setMessage({ type: "danger", text: errorMessage(err) });
        }
    };

    return (
        <div>
            <h1 className="page-title">Tài liệu môn học</h1>
            <p className="text-secondary">
                Upload tài liệu PDF, DOCX, TXT cho từng môn, sau đó bấm <b>Đọc tài liệu</b> để hệ thống đưa
                vào kho tri thức cho AI trả lời.
            </p>

            {message && <div className={`alert alert-${message.type} py-2`}>{message.text}</div>}

            {/* FORM UPLOAD */}
            <form className="card-panel mb-4" onSubmit={handleUpload}>
                <div className="row g-3 align-items-end">
                    <div className="col-12 col-md-3">
                        <label className="form-label small fw-semibold">Môn học</label>
                        <select className="form-select" value={form.subject_id} required
                                onChange={(e) => setForm({ ...form, subject_id: e.target.value })}>
                            {subjects.length === 0 && <option value="">Bạn chưa có môn học nào</option>}
                            {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} - {s.name}</option>)}
                        </select>
                    </div>
                    <div className="col-12 col-md-3">
                        <label className="form-label small fw-semibold">Tiêu đề (không bắt buộc)</label>
                        <input className="form-control" value={form.title} placeholder="Mặc định = tên file"
                               onChange={(e) => setForm({ ...form, title: e.target.value })} />
                    </div>
                    <div className="col-12 col-md-4">
                        <label className="form-label small fw-semibold">File (PDF, DOCX, TXT)</label>
                        <input ref={fileInput} type="file" className="form-control" required accept=".pdf,.docx,.txt"
                               onChange={(e) => setForm({ ...form, file: e.target.files[0] || null })} />
                    </div>
                    <div className="col-12 col-md-2 d-grid">
                        <button className="btn btn-primary" disabled={!form.file || !form.subject_id || progress !== null}>
                            <Upload size={16} className="me-1" />
                            {progress !== null ? `${progress}%` : "Upload"}
                        </button>
                    </div>
                </div>
            </form>

            {/* DANH SÁCH */}
            <div className="card-panel">
                <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
                    <h2 className="h6 fw-bold mb-0">Tài liệu của tôi ({documents.length})</h2>
                    <select className="form-select form-select-sm w-auto" value={filterSubject}
                            onChange={(e) => setFilterSubject(e.target.value)}>
                        <option value="">Tất cả môn</option>
                        {subjects.map((s) => <option key={s.id} value={s.id}>{s.code}</option>)}
                    </select>
                </div>

                <div className="table-responsive">
                    <table className="table table-hover align-middle table-panel mb-0">
                        <thead>
                            <tr>
                                <th>Tiêu đề</th><th>Môn</th><th>Loại</th><th>Dung lượng</th>
                                <th>Ngày upload</th><th>Trạng thái</th><th></th>
                            </tr>
                        </thead>
                        <tbody>
                            {documents.length === 0 && (
                                <tr><td colSpan="7" className="text-center text-secondary py-4">Chưa có tài liệu nào</td></tr>
                            )}
                            {documents.map((doc) => {
                                const status = STATUS[doc.status] || STATUS.PENDING;
                                return (
                                    <tr key={doc.id}>
                                        <td className="fw-semibold">{doc.title}</td>
                                        <td>{subjectCode(doc.subject_id)}</td>
                                        <td><span className="badge text-bg-light border text-uppercase">{doc.file_type}</span></td>
                                        <td>{formatSize(doc.file_size)}</td>
                                        <td>{new Date(doc.uploaded_at).toLocaleString("vi-VN")}</td>
                                        <td style={{ minWidth: 170 }}>
                                            <span className={`badge text-bg-${status.badge}`}>{status.label}</span>
                                            {doc.status === "PROCESSING" && (
                                                <div className="progress mt-1" style={{ height: 14 }}>
                                                    <div className="progress-bar progress-bar-striped progress-bar-animated"
                                                         role="progressbar" style={{ width: `${doc.progress}%` }}
                                                         aria-valuenow={doc.progress} aria-valuemin={0} aria-valuemax={100}>
                                                        {doc.progress}%
                                                    </div>
                                                </div>
                                            )}
                                            {doc.status === "FAILED" && doc.error_message && (
                                                <div className="text-danger small mt-1">{doc.error_message}</div>
                                            )}
                                        </td>
                                        <td className="text-end text-nowrap">
                                            <button className="btn btn-sm btn-outline-primary me-1"
                                                    title="Đưa tài liệu vào kho tri thức"
                                                    disabled={doc.status === "PROCESSING"}
                                                    onClick={() => handleProcess(doc)}>
                                                <BookOpen size={15} className="me-1" />
                                                {doc.status === "COMPLETED" ? "Đọc lại" : "Đọc tài liệu"}
                                            </button>
                                            <button className="btn btn-sm btn-outline-secondary me-1" title="Tải về"
                                                    onClick={() => downloadDocument(doc)}><Download size={15} /></button>
                                            <button className="btn btn-sm btn-outline-danger" title="Xóa"
                                                    onClick={() => handleDelete(doc)}><Trash2 size={15} /></button>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}

export default Documents;
