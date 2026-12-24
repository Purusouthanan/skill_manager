/**
 * Base HTTP client for all /api/v1 requests.
 * Attaches Authorization: Bearer <access_token> and parses the standard
 * error shape: { error: { code, message, details } }.
 */

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const TOKEN_KEY = "skillgap_access_token";
const USER_KEY = "skillgap_learner_session";

export class ApiError extends Error {
  constructor(status, code, message, details = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredSession(session) {
  if (session?.access_token) {
    localStorage.setItem(TOKEN_KEY, session.access_token);
  }
  localStorage.setItem(
    USER_KEY,
    JSON.stringify({
      learner_id: session.learner_id,
      full_name: session.full_name,
      email: session.email,
    })
  );
}

export function getStoredUser() {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function clearStoredSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

function parseErrorPayload(status, payload) {
  // FastAPI HTTPException(detail={ error: { code, message, details } })
  const nested = payload?.detail?.error || payload?.error;
  if (nested && typeof nested === "object") {
    return new ApiError(
      status,
      nested.code || "REQUEST_FAILED",
      nested.message || "The request could not be completed.",
      Array.isArray(nested.details) ? nested.details : []
    );
  }
  if (Array.isArray(payload?.detail)) {
    const first = payload.detail[0];
    const msg = first?.msg || "Validation failed. Please check your inputs.";
    return new ApiError(status, "VALIDATION_ERROR", msg, payload.detail);
  }
  if (typeof payload?.detail === "string") {
    return new ApiError(status, "REQUEST_FAILED", payload.detail);
  }
  return new ApiError(
    status,
    status === 401 ? "UNAUTHORIZED" : "REQUEST_FAILED",
    status >= 500
      ? "The backend server encountered an error. Please try again later."
      : `Request failed with status ${status}.`
  );
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    Accept: "application/json",
    ...(options.body !== undefined ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    });
  } catch {
    throw new ApiError(
      0,
      "NETWORK_ERROR",
      "Unable to reach the backend API server. Verify FastAPI is running and CORS/proxy settings are configured."
    );
  }

  if (response.status === 204) {
    return null;
  }

  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
  }

  if (!response.ok) {
    throw parseErrorPayload(response.status, payload);
  }

  return payload;
}
