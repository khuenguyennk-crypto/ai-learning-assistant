import api from "./axios";

export const loginWithGoogle = (idToken) =>
    api.post("/auth/google", { id_token: idToken }).then((r) => r.data);

export const loginWithPassword = (email, password) =>
    api.post("/auth/login", { email, password }).then((r) => r.data);

export const registerAccount = ({ email, password, full_name }) =>
    api.post("/auth/register", { email, password, full_name }).then((r) => r.data);

export const getMe = () => api.get("/auth/me").then((r) => r.data);
