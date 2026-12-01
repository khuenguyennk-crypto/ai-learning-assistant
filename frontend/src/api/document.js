import api, { downloadFile } from "./axios";

export const getDocuments = (params) => api.get("/documents", { params }).then((r) => r.data);

export const uploadDocument = ({ subject_id, title, file }, onProgress) => {
    const form = new FormData();
    form.append("subject_id", subject_id);
    if (title) form.append("title", title);
    form.append("file", file);
    return api
        .post("/documents", form, {
            onUploadProgress: (e) => onProgress?.(Math.round((e.loaded * 100) / (e.total || 1))),
        })
        .then((r) => r.data);
};

export const deleteDocument = (id) => api.delete(`/documents/${id}`);

// Đọc tài liệu (parse -> chunk -> embedding -> FAISS). Chạy nền, theo dõi bằng getDocuments()
export const processDocument = (id) => api.post(`/documents/${id}/process`).then((r) => r.data);

export const downloadDocument = (doc) => downloadFile(`/documents/${doc.id}/download`, doc.original_name || doc.title);
