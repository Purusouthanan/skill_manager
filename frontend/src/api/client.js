import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

const TOKEN_KEY = "skillpath_access_token";
const LEARNER_KEY = "skillpath_learner";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredSession(token, learner) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  }
  if (learner) {
    localStorage.setItem(LEARNER_KEY, JSON.stringify(learner));
  }
}

export function getStoredLearner() {
  const raw = localStorage.getItem(LEARNER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function clearStoredSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(LEARNER_KEY);
}

export function extractErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  const payload = error?.response?.data;
  if (payload?.error?.message) {
    return payload.error.message;
  }
  if (typeof payload?.detail === "string") {
    return payload.detail;
  }
  if (error?.message) {
    return error.message;
  }
  return fallback;
}

export function extractErrorCode(error) {
  return error?.response?.data?.error?.code || null;
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      const code = extractErrorCode(error);
      // Avoid clearing session during a failed login attempt
      if (code !== "INVALID_CREDENTIALS") {
        clearStoredSession();
      }
    }
    return Promise.reject(error);
  }
);

export default apiClient;
