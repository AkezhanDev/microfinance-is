// State of the page frame: the side menu (wide or a 64 px rail), its groups, and the assistant panel on the right.
// Saved in localStorage, so a reload keeps it. The menu is a rail while a docked panel is open (SAP rule), and comes back after.
import { useEffect, useState, useSyncExternalStore } from "react";

export const WIDE_QUERY = "(min-width: 1280px)"; // the panel is docked from this width, below it slides over the page
const KEYS = { rail: "mf_nav_rail", groups: "mf_nav_groups", panel: "mf_panel_open" };

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* private window: the state lives until reload */
  }
}

interface Shell {
  rail: boolean; // the person chose a narrow menu
  panel: boolean; // the assistant panel is open
  closedGroups: Record<string, boolean>; // group id -> the person closed (true) or opened (false) it
}

function load(): Shell {
  let closedGroups: Record<string, boolean> = {};
  try {
    closedGroups = JSON.parse(read(KEYS.groups) ?? "{}") as Record<string, boolean>;
  } catch {
    /* a broken value: start with the defaults */
  }
  return { rail: read(KEYS.rail) === "1", panel: read(KEYS.panel) === "1", closedGroups };
}

let state: Shell = load();
const listeners = new Set<() => void>();

function set(next: Partial<Shell>) {
  state = { ...state, ...next };
  write(KEYS.rail, state.rail ? "1" : "0");
  write(KEYS.panel, state.panel ? "1" : "0");
  write(KEYS.groups, JSON.stringify(state.closedGroups));
  listeners.forEach((l) => l());
}

export const toggleRail = () => set({ rail: !state.rail });
export const setPanel = (panel: boolean) => set({ panel });
export const togglePanel = () => set({ panel: !state.panel });
export const toggleGroup = (id: string, isOpenNow: boolean) => set({ closedGroups: { ...state.closedGroups, [id]: isOpenNow } });

export function useShell(): Shell {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => state,
  );
}

export function useWide(): boolean {
  const [wide, setWide] = useState(() => typeof window !== "undefined" && window.matchMedia?.(WIDE_QUERY).matches === true);
  useEffect(() => {
    const query = window.matchMedia?.(WIDE_QUERY);
    if (!query) return;
    const on = () => setWide(query.matches);
    query.addEventListener("change", on);
    on();
    return () => query.removeEventListener("change", on);
  }, []);
  return wide;
}

/** For tests: back to the empty state, or (reload = true) read again from localStorage like a page reload. */
export function resetShell(reload = false) {
  state = reload ? load() : { rail: false, panel: false, closedGroups: {} };
  listeners.forEach((l) => l());
}
