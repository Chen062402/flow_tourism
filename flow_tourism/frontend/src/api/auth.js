import api from "@/utils/http";

export const adminLogin = (payload) => api.post("/api/v1/auth/login", payload);
export const visitorLogin = (payload) => api.post("/api/v1/auth/visitor-login", payload);
export const refreshToken = () => api.post("/api/v1/auth/refresh");
