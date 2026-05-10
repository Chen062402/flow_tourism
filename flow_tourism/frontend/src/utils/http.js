import axios from "axios";
import { useUserStore } from "@/store/user";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 8000
});

api.interceptors.request.use((config) => {
  const store = useUserStore();
  if (store.token) {
    config.headers.Authorization = `Bearer ${store.token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message = error?.response?.data?.msg || "服务繁忙，请稍后再试";
    return Promise.reject(new Error(message));
  }
);

export default api;
