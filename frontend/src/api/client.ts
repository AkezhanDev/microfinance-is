// The only place that talks to the server: fetch + session cookie + CSRF header + language header.
import i18n from "../i18n";
import { setOffline, trackRequest } from "../lib/connection";
import { sleep } from "../lib/sleep";

export interface FieldErrors {
  [field: string]: string;
}

/** Every API error has this shape: {detail, code, fields}. */
export class ApiError extends Error {
  status: number;
  code: string;
  fields: FieldErrors;
  /** Seconds from the Retry-After header (a 429 says when to try again), or null. */
  retryAfter: number | null;

  constructor(status: number, detail: string, code: string, fields: FieldErrors = {}, retryAfter: number | null = null) {
    super(detail);
    this.status = status;
    this.code = code;
    this.fields = fields;
    this.retryAfter = retryAfter;
  }
}

function cookie(name: string): string | null {
  const match = document.cookie.split("; ").find((c) => c.startsWith(name + "="));
  return match ? decodeURIComponent(match.slice(name.length + 1)) : null;
}

async function csrfToken(): Promise<string> {
  const existing = cookie("csrftoken");
  if (existing) return existing;
  const data = await send<{ csrfToken: string }>("GET", "/auth/csrf/");
  return cookie("csrftoken") ?? data.csrfToken;
}

/** How long a GET keeps trying while the server wakes up (Render free needs up to a minute). Tests set it to 0. */
export const wakeUp = { maxWaitMs: 75_000, delaysMs: [1500, 2500, 4000, 6000] };

/** A proxy answers 502, 503 or 504 while the API sleeps. These answers come before the API code ran. */
const WAKING_STATUS = new Set([502, 503, 504]);

async function attempt(method: string, path: string, headers: Record<string, string>, payload: BodyInit | undefined): Promise<Response> {
  const done = trackRequest();
  try {
    const response = await fetch("/api" + path, { method, headers, body: payload, credentials: "same-origin" });
    setOffline(false);
    return response;
  } finally {
    done();
  }
}

async function request(method: string, path: string, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    "Accept-Language": i18n.language || "en",
  };
  let payload: BodyInit | undefined;
  if (body instanceof FormData) {
    payload = body; // the browser sets the multipart header
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  if (method !== "GET") headers["X-CSRFToken"] = await csrfToken();
  // Only a GET is repeated by itself: it cannot change data. A POST that failed is shown to the person.
  const started = Date.now();
  for (let tries = 0; ; tries += 1) {
    const wait = wakeUp.delaysMs[Math.min(tries, wakeUp.delaysMs.length - 1)] ?? 0;
    const canRetry = method === "GET" && Date.now() - started + wait < wakeUp.maxWaitMs;
    try {
      const response = await attempt(method, path, headers, payload);
      if (WAKING_STATUS.has(response.status) && canRetry) {
        await sleep(wait);
        continue;
      }
      return response;
    } catch {
      const offline = typeof navigator !== "undefined" && navigator.onLine === false;
      if (offline) setOffline(true); // no waiting: the page retries when the browser is online again
      if (canRetry && !offline) {
        await sleep(wait);
        continue;
      }
      throw new ApiError(0, i18n.t("error.network"), "network");
    }
  }
}

async function toError(response: Response): Promise<ApiError> {
  const wait = Number(response.headers.get("Retry-After"));
  const retryAfter = Number.isFinite(wait) && wait > 0 ? Math.ceil(wait) : null;
  try {
    const data = await response.json();
    return new ApiError(response.status, String(data.detail ?? ""), String(data.code ?? "error"), data.fields ?? {}, retryAfter);
  } catch {
    // No JSON: a proxy page (the server is starting or down) or a crash. Plain words, never the raw text.
    const key = WAKING_STATUS.has(response.status) ? "error.unavailable" : response.status >= 500 ? "error.serverProblem" : "error.generic";
    return new ApiError(response.status, i18n.t(key), "error", {}, retryAfter);
  }
}

async function send<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await request(method, path, body);
  if (!response.ok) throw await toError(response);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  get: <T>(path: string) => send<T>("GET", path),
  post: <T>(path: string, body?: unknown) => send<T>("POST", path, body),
  patch: <T>(path: string, body?: unknown) => send<T>("PATCH", path, body),
  delete: <T = void>(path: string) => send<T>("DELETE", path),
};

/** POST that returns a file (backup). */
export async function downloadPost(path: string): Promise<{ blob: Blob; filename: string }> {
  const response = await request("POST", path);
  if (!response.ok) throw await toError(response);
  return { blob: await response.blob(), filename: filenameOf(response) };
}

/** GET that returns a file (late-clients CSV). */
export async function downloadGet(path: string): Promise<{ blob: Blob; filename: string }> {
  const response = await request("GET", path);
  if (!response.ok) throw await toError(response);
  return { blob: await response.blob(), filename: filenameOf(response) };
}

function filenameOf(response: Response): string {
  const header = response.headers.get("Content-Disposition") ?? "";
  return /filename="([^"]+)"/.exec(header)?.[1] ?? "download";
}

export function saveFile(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Query string from an object. Empty values are skipped. */
export function qs(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  }
  const text = search.toString();
  return text ? "?" + text : "";
}
