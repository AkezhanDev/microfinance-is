// "Your session expired": remembered for the login page, which shows it once. sessionStorage may be blocked, so every call is guarded.
const KEY = "mf_session_expired";

export function markSessionExpired() {
  try {
    sessionStorage.setItem(KEY, "1");
  } catch {
    /* the message is a convenience only */
  }
}

/** True while the login page should explain why the person is here. */
export function sessionExpired(): boolean {
  try {
    return sessionStorage.getItem(KEY) === "1";
  } catch {
    return false;
  }
}

export function clearSessionExpired() {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    /* nothing to clear */
  }
}
