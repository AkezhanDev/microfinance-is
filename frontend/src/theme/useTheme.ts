import { createContext, useContext } from "react";

import type { Mode, Resolved } from "./theme";

export interface ThemeValue {
  mode: Mode;
  resolved: Resolved;
  setMode: (mode: Mode) => void;
}

// Without a provider (a small test, for example) the theme is "system" and the switch does nothing.
export const ThemeContext = createContext<ThemeValue>({ mode: "system", resolved: "light", setMode: () => {} });

export function useTheme(): ThemeValue {
  return useContext(ThemeContext);
}
