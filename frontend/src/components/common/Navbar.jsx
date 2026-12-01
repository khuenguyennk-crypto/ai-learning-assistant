import { NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "../../context/AuthContext";

function Navbar() {
    const { user, logout } = useAuth();
    const navigate = useNavigate();

    const handleLogout = () => {
        logout();
        navigate("/login");
    };

    const displayName = user.full_name || user.email;
    const initials = displayName.split(" ").slice(-2).map((w) => w[0]).join("").toUpperCase();

    const linkClass = ({ isActive }) => `nav-link px-3 ${isActive ? "active fw-semibold" : ""}`;

    return (
        <nav className="navbar navbar-expand-md bg-white border-bottom app-navbar">
            <div className="container-fluid px-3 px-lg-4">
                <NavLink to="/" className="navbar-brand fw-bold">AI Learning Assistant</NavLink>

                <button className="navbar-toggler" type="button"
                        aria-label="Menu"
                        onClick={() => document.getElementById("mainNav").classList.toggle("show")}>
                    <span className="navbar-toggler-icon" />
                </button>

                <div className="collapse navbar-collapse" id="mainNav">
                    <ul className="navbar-nav me-auto">
                        <li className="nav-item"><NavLink to="/" end className={linkClass}>Môn học</NavLink></li>
                        <li className="nav-item"><NavLink to="/documents" className={linkClass}>Tài liệu</NavLink></li>
                    </ul>

                    <div className="d-flex align-items-center gap-2">
                        <div className="text-end me-1">
                            <div className="small fw-semibold lh-sm">{displayName}</div>
                            {user.full_name && <div className="small text-secondary lh-sm">{user.email}</div>}
                        </div>
                        {user.avatar ? (
                            <img src={user.avatar} alt="" className="rounded-circle" width="36" height="36"
                                 referrerPolicy="no-referrer" />
                        ) : (
                            <div className="avatar-fallback">{initials}</div>
                        )}
                        <button className="btn btn-outline-secondary btn-sm ms-2" onClick={handleLogout}>
                            Đăng xuất
                        </button>
                    </div>
                </div>
            </div>
        </nav>
    );
}

export default Navbar;
