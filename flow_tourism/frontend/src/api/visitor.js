import api from "@/utils/http";

export const visitorCheckIn = (payload) => api.post("/api/v1/visitor/check-in", payload);
export const visitorQrcodeCheckIn = (payload) => api.post("/api/v1/visitor/qrcode-check-in", payload);
export const visitorHeat = (params) => api.get("/api/v1/visitor/heat", { params });
export const visitorRecommend = (params) => api.get("/api/v1/visitor/recommend", { params });
export const visitorWarning = (params) => api.get("/api/v1/visitor/warning", { params });
export const visitorEntries = () => api.get("/api/v1/visitor/entries");
