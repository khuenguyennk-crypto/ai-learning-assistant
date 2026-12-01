import { Navigate, Route, Routes } from "react-router-dom";

import AppLayout from "./components/common/AppLayout";
import ProtectedRoute from "./components/common/ProtectedRoute";
import Chat from "./pages/Chat";
import Documents from "./pages/Documents";
import Login from "./pages/Login";
import Subjects from "./pages/Subjects";

function App() {
    return (
        <Routes>
            <Route path="/login" element={<Login />} />

            {/* Các trang cần đăng nhập, có thanh điều hướng */}
            <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
                <Route path="/" element={<Subjects />} />
                <Route path="/documents" element={<Documents />} />
            </Route>

            {/* Trang chat toàn màn hình */}
            <Route path="/subjects/:subjectId/chat" element={<ProtectedRoute><Chat /></ProtectedRoute>} />

            <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
    );
}

export default App;
