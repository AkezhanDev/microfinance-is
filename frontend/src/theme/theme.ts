// Colour mode: light, dark or system (follow the device). The choice is saved in localStorage.
export type Mode = "light" | "dark" | "system";
export type Resolved = "light" | "dark";

export const MODES: readonly Mode[] = ["light", "dark", "system"];
export const STORAGE_KEY = "mf_theme";
const QUERY = "(prefers-color-scheme: dark)";

export function savedMode(): Mode {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    if (value === "light" || value === "dark") return value;
  } catch {
    /* storage can be blocked: use system */
  }
  return "system";
}

export function saveMode(mode: Mode) {
  try {
    localStorage.setItem(STORAGE_KEY, mode);
  } catch {
    /* ignore */
  }
}

/** The media query of the device. It is null where matchMedia does not exist. */
export function systemQuery(): MediaQueryList | null {
  return typeof window !== "undefined" && typeof window.matchMedia === "function" ? window.matchMedia(QUERY) : null;
}

export function resolve(mode: Mode, systemDark: boolean): Resolved {
  if (mode === "system") return systemDark ? "dark" : "light";
  return mode;
}

/** Puts the theme on <html>. The CSS in index.css and theme-dark.css reads these attributes. */
export function applyTheme(mode: Mode, resolved: Resolved) {
  const root = document.documentElement;
  root.setAttribute("data-theme", resolved);
  root.setAttribute("data-theme-mode", mode);
  root.style.setProperty("color-scheme", resolved);
}
