import { createContext, useContext, useEffect, useState } from "react";

import { getMe, loginWithGoogle, loginWithPassword, registerAccount } from "../api/auth";
import { tokenStore } from "../api/axios";

const AuthContext = createContext(null);

function readCachedUser() {
    try {
        return JSON.parse(localStorage.getItem("user"));
    } catch {
        return null;
    }
}

export function AuthProvider({ children }) {
    const [user, setUser] = useState(readCachedUser);
    const [loading, setLoading] = useState(Boolean(tokenStore.access));

    // Mở lại trang -> kiểm tra token còn hợp lệ không
    useEffect(() => {
        if (!tokenStore.access) return;
        getMe()
            .then((me) => {
                setUser(me);
                localStorage.setItem("user", JSON.stringify(me));
            })
            .catch(() => {
                tokenStore.clear();
                setUser(null);
            })
            .finally(() => setLoading(false));
    }, []);

    // data = { access_token, user } do API trả về
    const applyAuth = (data) => {
        tokenStore.save(data.access_token);
        localStorage.setItem("user", JSON.stringify(data.user));
        setUser(data.user);
        return data.user;
    };

    const value = {
        user,
        loading,
        loginGoogle: async (credential) => applyAuth(await loginWithGoogle(credential)),
        loginPassword: async (email, password) => applyAuth(await loginWithPassword(email, password)),
        register: async (payload) => applyAuth(await registerAccount(payload)),
        logout: () => {
            tokenStore.clear();
            setUser(null);
        },
    };

    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => useContext(AuthContext);
