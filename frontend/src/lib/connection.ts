// The state of the connection to the server: "waking up" (a slow answer) and "offline".
// The API client reports to this store; <ConnectionBanner /> shows it. One mechanism for every page.
import { useSyncExternalStore } from "react";

export const SLOW_AFTER_MS = 3000;

export interface ConnectionState {
  /** At least one request has waited longer than SLOW_AFTER_MS (Render free wakes up after 15 minutes of sleep). */
  waking: boolean;
  /** The browser says there is no network. */
  offline: boolean;
}

let state: ConnectionState = { waking: false, offline: typeof navigator !== "undefined" && navigator.onLine === false };
let slowCount = 0;
const listeners = new Set<() => void>();

function set(next: Partial<ConnectionState>) {
  state = { ...state, ...next };
  listeners.forEach((l) => l());
}

/** Call before a request. Call the returned function when the request is over (answer or error). */
export function trackRequest(): () => void {
  let slow = false;
  const timer = setTimeout(() => {
    slow = true;
    slowCount += 1;
    set({ waking: true });
  }, SLOW_AFTER_MS);
  return () => {
    clearTimeout(timer);
    if (slow) {
      slowCount = Math.max(0, slowCount - 1);
      if (slowCount === 0) set({ waking: false });
    }
  };
}

export function setOffline(offline: boolean) {
  if (state.offline !== offline) set({ offline });
}

if (typeof window !== "undefined") {
  window.addEventListener("offline", () => setOffline(true));
  window.addEventListener("online", () => setOffline(false));
}

export function useConnection(): ConnectionState {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    () => state,
  );
}

/** For tests: back to the start state. */
export function resetConnection() {
  slowCount = 0;
  state = { waking: false, offline: false };
  listeners.forEach((l) => l());
}
