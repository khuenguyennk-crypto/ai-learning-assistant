import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";

import { errorMessage } from "../api/axios";
import GoogleLoginButton from "../components/auth/GoogleLoginButton";
import { useAuth } from "../context/AuthContext";
import "./Login.css";

const HAS_GOOGLE = Boolean(import.meta.env.VITE_GOOGLE_CLIENT_ID);

function Login() {
    const { user, loginGoogle, loginPassword, register } = useAuth();
    const navigate = useNavigate();
    const [mode, setMode] = useState("login"); // "login" | "register"
    const [form, setForm] = useState({ full_name: "", email: "", password: "" });
    const [error, setError] = useState("");
    const [submitting, setSubmitting] = useState(false);

    if (user) return <Navigate to="/" replace />;

    const run = async (action, fallback) => {
        setError("");
        setSubmitting(true);
        try {
            await action();
            navigate("/");
        } catch (err) {
            setError(errorMessage(err, fallback));
        } finally {
            setSubmitting(false);
        }
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        if (mode === "login") {
            run(() => loginPassword(form.email, form.password), "Đăng nhập thất bại");
        } else {
            run(() => register(form), "Đăng ký thất bại");
        }
    };

    return (
        <div className="login-container">
            <div className="login-card">
                <div className="login-logo">AI</div>
                <h2>AI Learning Assistant</h2>
                <p>Hỏi đáp với AI dựa trên chính tài liệu học tập của bạn</p>

                <form className="text-start mt-4" onSubmit={handleSubmit}>
                    {mode === "register" && (
                        <div className="mb-3">
                            <label className="form-label small fw-semibold">Họ và tên</label>
                            <input className="form-control" value={form.full_name}
                                   onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
                        </div>
                    )}
                    <div className="mb-3">
                        <label className="form-label small fw-semibold">Email</label>
                        <input type="email" className="form-control" required value={form.email}
                               onChange={(e) => setForm({ ...form, email: e.target.value })} />
                    </div>
                    <div className="mb-3">
                        <label className="form-label small fw-semibold">Mật khẩu</label>
                        <input type="password" className="form-control" required minLength={6} maxLength={72}
                               value={form.password}
                               onChange={(e) => setForm({ ...form, password: e.target.value })} />
                    </div>
                    <button className="btn btn-primary w-100" disabled={submitting}>
                        {submitting ? "Đang xử lý..." : mode === "login" ? "Đăng nhập" : "Tạo tài khoản"}
                    </button>
                </form>

                <button type="button" className="btn btn-link btn-sm mt-2"
                        onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
                    {mode === "login" ? "Chưa có tài khoản? Đăng ký" : "Đã có tài khoản? Đăng nhập"}
                </button>

                {HAS_GOOGLE && (
                    <>
                        <div className="text-secondary small my-2">hoặc</div>
                        <div className="d-flex justify-content-center">
                            <GoogleLoginButton
                                onCredential={(credential) => run(() => loginGoogle(credential), "Đăng nhập Google thất bại")}
                                onError={setError}
                            />
                        </div>
                    </>
                )}

                {error && <div className="alert alert-danger small mt-3 mb-0">{error}</div>}
            </div>
        </div>
    );
}

export default Login;
