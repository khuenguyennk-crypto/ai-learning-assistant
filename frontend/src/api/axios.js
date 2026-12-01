import axios from "axios";

const api = axios.create({
    baseURL: `${import.meta.env.VITE_API_URL || ""}/api`,
});

export const tokenStore = {
    get access() { return localStorage.getItem("access"); },
    save(token) { localStorage.setItem("access", token); },
    clear() {
        localStorage.removeItem("access");
        localStorage.removeItem("user");
    },
};

api.interceptors.request.use((config) => {
    const token = tokenStore.access;
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
});

const PUBLIC_AUTH_URLS = ["/auth/login", "/auth/register", "/auth/google"];

api.interceptors.response.use(
    (response) => response,
    (error) => {
        const url = error.config?.url || "";
        const isPublicCall = PUBLIC_AUTH_URLS.some((p) => url.startsWith(p));
        if (error.response?.status === 401 && !isPublicCall) {
            tokenStore.clear();
            if (!window.location.pathname.startsWith("/login")) window.location.href = "/login";
        }
        return Promise.reject(error);
    }
);

export function errorMessage(error, fallback = "Đã có lỗi xảy ra") {
    const data = error?.response?.data;
    if (!data) return error?.message || fallback;
    if (typeof data === "string") return fallback;
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail) && data.detail.length) {
        const first = data.detail[0];
        const field = Array.isArray(first.loc) ? first.loc.slice(1).join(".") : "";
        return field ? `${field}: ${first.msg}` : first.msg;
    }
    return fallback;
}

export async function downloadFile(url, filename) {
    const res = await api.get(url, { responseType: "blob" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(res.data);
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export default api;
