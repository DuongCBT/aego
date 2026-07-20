// Thin fetch wrapper around the FastAPI backend. Unwraps the backend's
// {success, data, timestamp} / {success:false, error:{code,message,details}}
// envelope, injects the stored JWT, and retries exactly once through a
// silent refresh on a 401 before giving up and forcing a re-login.

const API_BASE_URL: string = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000/api/v1";

const ACCESS_TOKEN_KEY = "aego.accessToken";
const REFRESH_TOKEN_KEY = "aego.refreshToken";

export interface ApiErrorDetail {
  code: string;
  message: string;
  details: unknown[];
}

export class ApiError extends Error {
  code: string;
  details: unknown[];
  status: number;

  constructor(status: number, detail: ApiErrorDetail) {
    super(detail.message);
    this.name = "ApiError";
    this.code = detail.code;
    this.details = detail.details;
    this.status = status;
  }
}

export function getAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setTokens(accessToken: string, refreshToken: string): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
}

export function clearTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

type Query = Record<string, string | number | boolean | undefined | null>;

interface RequestOptions {
  method?: string;
  body?: unknown;
  query?: Query;
  skipAuth?: boolean;
  isRetry?: boolean;
}

function buildUrl(path: string, query?: Query): string {
  const url = new URL(API_BASE_URL.replace(/\/$/, "") + path, window.location.origin);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined && value !== null) url.searchParams.set(key, String(value));
    }
  }
  return url.toString();
}

let refreshPromise: Promise<boolean> | null = null;

async function tryRefreshToken(): Promise<boolean> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return false;
  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const response = await fetch(buildUrl("/auth/refresh"), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
        if (!response.ok) return false;
        const payload = await response.json().catch(() => null);
        if (!payload?.success) return false;
        setTokens(payload.data.access_token, payload.data.refresh_token);
        return true;
      } catch {
        return false;
      } finally {
        refreshPromise = null;
      }
    })();
  }
  return refreshPromise;
}

async function rawRequest<T>(path: string, options: RequestOptions): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (!options.skipAuth) {
    const token = getAccessToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(buildUrl(path, options.query), {
    method: options.method ?? "GET",
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });

  if (response.status === 401 && !options.skipAuth && !options.isRetry) {
    const refreshed = await tryRefreshToken();
    if (refreshed) {
      return rawRequest<T>(path, { ...options, isRetry: true });
    }
    clearTokens();
    window.dispatchEvent(new CustomEvent("aego:unauthenticated"));
    throw new ApiError(401, { code: "Unauthenticated", message: "Session expired", details: [] });
  }

  const payload = await response.json().catch(() => null);

  if (!response.ok || payload?.success === false) {
    const errorDetail: ApiErrorDetail = payload?.error ?? {
      code: "UnknownError",
      message: response.statusText || "Request failed",
      details: [],
    };
    throw new ApiError(response.status, errorDetail);
  }

  return payload.data as T;
}

/** Raw Response for binary/file endpoints (download, export) - caller reads
 * .blob()/.text() and the Content-Disposition header itself. */
async function download(path: string, query?: Query): Promise<Response> {
  const token = getAccessToken();
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(buildUrl(path, query), { headers });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const errorDetail: ApiErrorDetail = payload?.error ?? {
      code: "UnknownError", message: response.statusText, details: [],
    };
    throw new ApiError(response.status, errorDetail);
  }
  return response;
}

/** multipart/form-data upload (file upload) - caller builds the FormData. */
async function upload<T>(path: string, formData: FormData): Promise<T> {
  const token = getAccessToken();
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(buildUrl(path), { method: "POST", headers, body: formData });
  const payload = await response.json().catch(() => null);
  if (!response.ok || payload?.success === false) {
    const errorDetail: ApiErrorDetail = payload?.error ?? {
      code: "UnknownError", message: response.statusText, details: [],
    };
    throw new ApiError(response.status, errorDetail);
  }
  return payload.data as T;
}

export const apiClient = {
  get: <T>(path: string, query?: Query) => rawRequest<T>(path, { method: "GET", query }),
  post: <T>(path: string, body?: unknown, query?: Query) => rawRequest<T>(path, { method: "POST", body, query }),
  patch: <T>(path: string, body?: unknown) => rawRequest<T>(path, { method: "PATCH", body }),
  put: <T>(path: string, body?: unknown) => rawRequest<T>(path, { method: "PUT", body }),
  delete: <T>(path: string) => rawRequest<T>(path, { method: "DELETE" }),
  postSkipAuth: <T>(path: string, body?: unknown) => rawRequest<T>(path, { method: "POST", body, skipAuth: true }),
  upload,
  download,
};
