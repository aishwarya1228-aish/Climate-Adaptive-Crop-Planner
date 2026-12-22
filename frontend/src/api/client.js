import { DEMO_MODE, demoApiFetch, demoDownload } from "../demo/demoApi.js";

const BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

const TOKEN_KEY = "aci.access";
const REFRESH_KEY = "aci.refresh";

export const tokenStore = {
  get access() { return localStorage.getItem(TOKEN_KEY); },
  get refresh() { return localStorage.getItem(REFRESH_KEY); },
  set({ access_token, refresh_token }) {
    localStorage.setItem(TOKEN_KEY, access_token);
    localStorage.setItem(REFRESH_KEY, refresh_token);
  },
  clear() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

async function tryRefresh() {
  const refresh = tokenStore.refresh;
  if (!refresh) return null;
  const response = await fetch(`${BASE}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refresh }),
  });
  if (!response.ok) {
    tokenStore.clear();
    return null;
  }
  const tokens = await response.json();
  tokenStore.set(tokens);
  return tokens.access_token;
}

export async function apiFetch(path, options = {}, retried = false) {
  if (DEMO_MODE) return demoApiFetch(path, options);
  const headers = new Headers(options.headers || {});
  const token = tokenStore.access;
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && typeof options.body !== "string") {
    options = { ...options, body: JSON.stringify(options.body) };
  }
  if (options.body) headers.set("Content-Type", "application/json");

  let response;
  try {
    response = await fetch(`${BASE}${path}`, { ...options, headers });
  } catch (err) {
    throw new Error("Network error: backend unreachable");
  }
  if (response.status === 401 && !retried) {
    const refreshed = await tryRefresh();
    if (refreshed) return apiFetch(path, options, true);
    tokenStore.clear();
    window.dispatchEvent(new Event("aci:logout"));
  }
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      detail = typeof body.detail === "string" ? body.detail : detail;
    } catch (err) { /* keep default detail */ }
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  if (response.status === 204) return null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) return response.json();
  return response;
}

export const api = {
  get: (path) => apiFetch(path),
  post: (path, body) => apiFetch(path, { method: "POST", body: body ?? {} }),
  put: (path, body) => apiFetch(path, { method: "PUT", body }),
  patch: (path, body) => apiFetch(path, { method: "PATCH", body }),
  del: (path) => apiFetch(path, { method: "DELETE" }),
  postParams: (path, params) =>
    apiFetch(`${path}${path.includes("?") ? "&" : "?"}${new URLSearchParams(params).toString()}`, { method: "POST" }),
  download: async (path) => {
    if (DEMO_MODE) return demoDownload(path);
    const headers = new Headers();
    const token = tokenStore.access;
    if (token) headers.set("Authorization", `Bearer ${token}`);
    const response = await fetch(`${BASE}${path}`, { headers });
    if (!response.ok) throw new Error(`Download failed (${response.status})`);
    return response.blob();
  },
};
