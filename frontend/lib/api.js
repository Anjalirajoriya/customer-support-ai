import axios from "axios";

const API_BASE = "http://127.0.0.1:8000";

const api = axios.create({
  baseURL: API_BASE,
});

// Attach the auth token to every request automatically, if we have one
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export async function registerUser(email, password) {
  const res = await api.post("/register", { email, password });
  return res.data;
}

export async function loginUser(email, password) {
  const res = await api.post("/login", { email, password });
  return res.data; // { message, token }
}

export async function sendMessage(message, sessionId) {
  const res = await api.post("/chat", {
    message,
    session_id: sessionId || null,
  });
  return res.data; // { session_id, answer, sources, agents_used }
}

export default api;