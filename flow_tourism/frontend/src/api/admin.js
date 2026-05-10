import api from "@/utils/http";

export const adminLogin = (payload) => api.post("/api/v1/auth/login", payload);
export const adminDashboard = (params) => api.get("/api/v1/admin/dashboard", { params });
export const adminDashboardStats = (params) => api.get("/api/v1/admin/dashboard/stats", { params });
export const adminRealTime = () => api.get("/api/v1/admin/real-time");
export const adminPredict = (payload) => api.post("/api/v1/admin/predict", payload);
export const adminPredictAsync = (payload) => api.post("/api/v1/admin/predict-async", payload);
export const adminPredictAsyncStatus = (taskId) => api.get(`/api/v1/admin/predict-async/${taskId}`);
export const adminPredictSnapshot = (params) => api.get("/api/v1/admin/predict-snapshot", { params });
export const adminPredictCompare = (params) => api.get("/api/v1/admin/predict-compare", { params });
export const adminSchedule = () => api.get("/api/v1/admin/schedule");
export const adminStatistics = (params) => api.get("/api/v1/admin/statistics", { params });
export const adminRecords = (params) => api.get("/api/v1/admin/records", { params });
export const adminConfig = (payload) => api.post("/api/v1/admin/config", payload);
export const adminGenerateQrcode = (params) => api.get("/api/v1/admin/generate-qrcode", { params });
export const adminEntries = () => api.get("/api/v1/admin/entries");
export const adminCreateEntry = (payload) => api.post("/api/v1/admin/entries", payload);
export const adminUpdateEntry = (id, payload) => api.put(`/api/v1/admin/entries/${id}`, payload);
export const adminDeleteEntry = (id) => api.delete(`/api/v1/admin/entries/${id}`);
export const adminDispatchSuggestions = (payload) => api.post("/api/v1/admin/dispatch-suggestions", payload);
export const adminDispatchSuggestionsBatch = (payload) =>
	api.post("/api/v1/admin/dispatch-suggestions/batch", payload);
export const adminDispatchSuggestionList = (params) => api.get("/api/v1/admin/dispatch-suggestions", { params });
export const adminDispatchSuggestionUpdate = (id, payload) =>
	api.patch(`/api/v1/admin/dispatch-suggestions/${id}`, payload);
export const adminDispatchSuggestionCreate = (payload) =>
	api.post("/api/v1/admin/dispatch-suggestions/manual", payload);
export const adminDispatchSuggestionDelete = (id) =>
	api.delete(`/api/v1/admin/dispatch-suggestions/${id}`);
